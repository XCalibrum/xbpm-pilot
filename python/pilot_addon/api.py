# SPDX-License-Identifier: Apache-2.0
"""API dodatku. Każdy zalogowany tworzy piloty i widzi swoje, publiczne oraz udostępnione mu.

Zmienia i usuwa właściciel albo administrator. Dostępy osób i grup trzyma platforma (``share_kinds``).
Naciśnięcie przycisku działa z prawami naciskającego, a akcja pochodzi wyłącznie z zapisanego układu.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import DomainError, Forbidden, NotFound
from pilot_addon.actions import DENIED, Actions
from pilot_addon.agent import Pilots, agent_tools
from pilot_addon.client import client_router
from pilot_addon.layout import LayoutError, count_elements, elements, validate
from pilot_addon.mcp import Sharing, mcp_servers
from pilot_addon.store import Store

MAX_NAME = 80


class NewPilot(BaseModel):
    name: str = Field(max_length=MAX_NAME)


class Change(BaseModel):
    name: str = Field(max_length=MAX_NAME)
    layout: dict[str, Any]


class Press(BaseModel):
    """Tylko wskazanie przycisku. Akcji ani argumentów klient nie przysyła (inne pola są odrzucane)."""

    model_config = ConfigDict(extra="forbid")

    element_id: str = Field(max_length=40)
    #: ``key`` z opisu akcji, którą człowiek widział: gdy przycisk się zmienił, nic nie uruchamiamy
    seen: str = Field(default="", max_length=64)


def _bad(message: str) -> DomainError:
    return DomainError("pilot.invalid", message, status_code=422)


def _name(value: str) -> str:
    name = value.strip()
    if not name or "\x00" in name:
        raise _bad("Podaj nazwę pilota.")
    return name


def _limit(value: int) -> int:
    return max(1, min(value, 200))


def create_router(host: Any) -> APIRouter:
    store = Store(host.data_dir)
    #: kto widzi i naciska piloty, a kto je tworzy i zmienia (role w XBPM)
    viewer, author = host.require("remote.view"), host.require("remote.manage")
    router = APIRouter()

    def editable(actor: Any, pilot: dict[str, Any]) -> bool:
        return actor.can("remote.manage") and host.can_edit(actor, pilot["owner_id"])

    def visible(actor: Any, pilot: dict[str, Any]) -> bool:
        return actor.can("remote.view") and host.can_view(
            actor, pilot["id"], pilot["owner_id"], pilot["visibility"]
        )

    def public(
        actor: Any, pilot: dict[str, Any], *, layout: bool = False
    ) -> dict[str, Any]:
        out = {
            "id": pilot["id"],
            "name": pilot["name"],
            "owner_id": pilot["owner_id"],
            "owner_name": pilot["created_by"],
            "visibility": pilot["visibility"],
            "editable": editable(actor, pilot),
            "rows": len(pilot["layout"]["rows"]),
            "buttons": count_elements(pilot["layout"]),
            "created_at": pilot["created_at"],
            "created_by": {"id": pilot["owner_id"], "name": pilot["created_by"]},
            "updated_at": pilot["updated_at"],
            "updated_by": {"id": pilot["updated_by_id"], "name": pilot["updated_by"]},
        }
        if layout:
            out["layout"] = pilot["layout"]
        return out

    async def opened(s: Any, actor: Any, pilot: dict[str, Any]) -> dict[str, Any]:
        """Pilot z układem i opisem akcji dla tej osoby. Kto nie edytuje, nie dostaje akcji z układu."""
        out = public(actor, pilot, layout=True)
        actions = Actions(host, s, actor)
        out["actions"] = {
            e["id"]: await actions.describe(e["action"])
            for e in elements(pilot["layout"])
            if e["action"]
        }
        if not out["editable"]:
            for e in elements(out["layout"]):  # świeża kopia z bazy
                e["action"] = None
        return out

    def found(actor: Any, pilot_id: str) -> dict[str, Any]:
        pilot = store.get(pilot_id)
        if pilot is None or not visible(actor, pilot):
            raise NotFound("pilot", pilot_id)
        return pilot

    def owned(actor: Any, pilot_id: str) -> dict[str, Any]:
        actor.require("remote.manage")
        pilot = found(actor, pilot_id)
        if not editable(actor, pilot):
            raise Forbidden("Tego pilota zmienia tylko właściciel albo administrator.")
        return pilot

    @router.get("/pilots")
    async def listing(actor: Any = Depends(viewer)) -> dict[str, Any]:
        return {"items": [public(actor, p) for p in store.all() if visible(actor, p)]}

    session = Depends(host.db_session)

    @router.post("/pilots", status_code=201)
    async def create(body: NewPilot, actor: Any = Depends(author)) -> dict[str, Any]:
        pilot = store.create(actor.user_id, actor.display_name, _name(body.name))
        return {**public(actor, pilot, layout=True), "actions": {}}

    @router.get("/pilots/{pilot_id}")
    async def one(
        pilot_id: str, actor: Any = Depends(viewer), s: Any = session
    ) -> dict[str, Any]:
        return await opened(s, actor, found(actor, pilot_id))

    async def checked(
        s: Any, actor: Any, before: dict[str, Any], raw: Any
    ) -> dict[str, Any]:
        """Czysty układ. Nową albo zmienioną akcję może zapisać tylko ktoś, kto sam ma do niej dostęp."""
        try:
            layout = validate(raw)
        except LayoutError as exc:
            raise _bad(str(exc)) from None
        kept = [e["action"] for e in elements(before)]
        actions = Actions(host, s, actor)
        for element in elements(layout):
            action = element["action"]
            if not action or action in kept:
                continue
            if (await actions.describe(action))["reason"] in DENIED:
                raise DomainError(
                    "pilot.action_denied",
                    "Nie masz dostępu do akcji jednego z przycisków. Wybierz proces albo narzędzie, "
                    "które możesz sam uruchomić.",
                    status_code=403,
                )
        return layout

    @router.put("/pilots/{pilot_id}")
    async def save(
        pilot_id: str,
        body: Change,
        actor: Any = Depends(author),
        s: Any = session,
    ) -> dict[str, Any]:
        before = owned(actor, pilot_id)
        layout = await checked(s, actor, before["layout"], body.layout)
        store.save(
            pilot_id, _name(body.name), layout, actor.user_id, actor.display_name
        )
        await sharing.refresh(s, actor, pilot_id)
        return await opened(s, actor, found(actor, pilot_id))

    @router.post("/pilots/{pilot_id}/press")
    async def press(
        pilot_id: str,
        body: Press,
        actor: Any = Depends(viewer),
        s: Any = session,
    ) -> dict[str, Any]:
        return await press_stored(s, actor, pilot_id, body.element_id, body.seen)

    # -------------------------------------------------------- wybór akcji w edytorze

    @router.get("/processes")
    async def processes(
        q: str = "",
        limit: int = 20,
        offset: int = 0,
        actor: Any = Depends(author),
        s: Any = session,
    ) -> dict[str, Any]:
        page = await host.processes(
            s, actor, q=q[:100], limit=_limit(limit), offset=max(0, offset)
        )
        return dict(page)

    @router.get("/agents")
    async def agents(
        q: str = "",
        limit: int = 20,
        offset: int = 0,
        actor: Any = Depends(author),
        s: Any = session,
    ) -> dict[str, Any]:
        page = await host.agents(
            s, actor, q=q[:100], limit=_limit(limit), offset=max(0, offset)
        )
        return dict(page)

    @router.get("/servers")
    async def servers(
        q: str = "",
        limit: int = 20,
        offset: int = 0,
        actor: Any = Depends(author),
        s: Any = session,
    ) -> dict[str, Any]:
        page = await host.mcp_servers(
            s, actor, q=q[:100], limit=_limit(limit), offset=max(0, offset)
        )
        return dict(page)

    @router.get("/servers/{server_id}/tools")
    async def tools(
        server_id: str,
        q: str = "",
        name: str = "",
        limit: int = 20,
        offset: int = 0,
        actor: Any = Depends(author),
        s: Any = session,
    ) -> dict[str, Any]:
        server = await host.mcp_tools(s, actor, server_id)
        if server is None:
            raise NotFound("serwer MCP", server_id)
        needle = q.strip().lower()
        rows = [
            {
                "id": t["name"],
                "name": t["name"],
                "description": t.get("description") or "",
                "input_schema": t.get("input_schema") or {},
            }
            for t in server["tools"]
            if (not name or t["name"] == name)
            and needle in f"{t['name']} {t.get('description') or ''}".lower()
        ]
        start = max(0, offset)
        return {"items": rows[start : start + _limit(limit)], "total": len(rows)}

    @router.delete("/pilots/{pilot_id}", status_code=204)
    async def remove(
        pilot_id: str, actor: Any = Depends(author), s: Any = session
    ) -> None:
        pilot = owned(actor, pilot_id)
        await sharing.drop(s, actor, pilot)
        store.delete(pilot_id)

    # -------------------------------------------------------- udostępnienie agentom (serwer MCP)

    sharing = Sharing(host, store)

    @router.get("/pilots/{pilot_id}/agents")
    async def agents_state(
        pilot_id: str, actor: Any = Depends(author), s: Any = session
    ) -> dict[str, Any]:
        return await sharing.state(s, actor, owned(actor, pilot_id))

    @router.post("/pilots/{pilot_id}/agents")
    async def agents_on(
        pilot_id: str, actor: Any = Depends(author), s: Any = session
    ) -> dict[str, Any]:
        await sharing.publish(s, actor, owned(actor, pilot_id))
        return await sharing.state(s, actor, owned(actor, pilot_id))

    @router.delete("/pilots/{pilot_id}/agents")
    async def agents_off(
        pilot_id: str, actor: Any = Depends(author), s: Any = session
    ) -> dict[str, Any]:
        await sharing.drop(s, actor, owned(actor, pilot_id))
        return await sharing.state(s, actor, owned(actor, pilot_id))

    # -------------------------------------------------------- udostępnianie (okno platformy)

    async def get_shared(pilot_id: str) -> dict[str, Any] | None:
        pilot = store.get(pilot_id)
        if pilot is None:
            return None
        return {k: pilot[k] for k in ("owner_id", "name", "visibility")}

    async def set_visibility(pilot_id: str, visibility: str) -> None:
        store.set_visibility(pilot_id, visibility)

    async def find_ids(prefix: str) -> list[str]:
        return store.ids(prefix)

    router.share_kinds = {  # type: ignore[attr-defined]
        "pilot": {
            "label": "pilot",
            "get": get_shared,
            "set_visibility": set_visibility,
            "find": find_ids,
        }
    }
    # -------------------------------------------------------- narzędzia agentów (XBPM, A21)

    async def press_stored(
        s: Any, actor: Any, pilot_id: str, element_id: str, seen: str
    ) -> dict[str, Any]:
        """Naciśnięcie: akcja wyłącznie z zapisanego pilota, z prawami naciskającego."""
        pilot = found(actor, pilot_id)
        element = next(
            (e for e in elements(pilot["layout"]) if e["id"] == element_id), None
        )
        if element is None or not element["action"]:
            raise _bad("Ten przycisk nie ma akcji.")
        actions = Actions(host, s, actor)
        info = await actions.describe(element["action"])
        if info["reason"] == "not_in_app":
            raise DomainError(
                "pilot.not_in_app",
                "To, co uruchamia ten przycisk, nie jest dostępne w tej aplikacji.",
                status_code=403,
            )
        if not info["available"]:
            raise DomainError(
                "pilot.unavailable",
                "Ten przycisk nie jest dla Ciebie dostępny. Potrzebujesz dostępu do tego, co uruchamia.",
                status_code=403,
            )
        if seen and seen != info["key"]:
            raise DomainError(
                "pilot.changed",
                "Ten przycisk ktoś właśnie zmienił. Sprawdź, co teraz uruchamia, i naciśnij ponownie.",
                status_code=409,
            )
        return await actions.run(element["action"], f"Pilot: {pilot['name']}")

    if hasattr(host, "client_actor"):  # XBPM z trasami dla aplikacji
        router.client_api = client_router(  # type: ignore[attr-defined]
            host, store, visible, found, press_stored
        )

    if hasattr(host, "save_agent_server"):  # XBPM z serwerami MCP dodatków
        router.mcp_servers = mcp_servers(  # type: ignore[attr-defined]
            host, store, visible, press_stored
        )

    pilots = Pilots(
        store, public, opened, visible, found, owned, checked, _name, sharing
    )
    router.agent_tools = agent_tools(host, pilots)  # type: ignore[attr-defined]
    return router
