# SPDX-License-Identifier: Apache-2.0
"""API dodatku. Każdy zalogowany tworzy piloty i widzi swoje, publiczne oraz udostępnione mu.

Zmienia i usuwa właściciel albo administrator. Dostępy osób i grup trzyma platforma (``share_kinds``).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.core.errors import DomainError, Forbidden, NotFound
from pilot_addon.layout import LayoutError, count_elements, validate
from pilot_addon.store import Store

MAX_NAME = 80


class NewPilot(BaseModel):
    name: str = Field(max_length=MAX_NAME)


class Change(BaseModel):
    name: str = Field(max_length=MAX_NAME)
    layout: dict[str, Any]


def _bad(message: str) -> DomainError:
    return DomainError("pilot.invalid", message, status_code=422)


def _name(value: str) -> str:
    name = value.strip()
    if not name or "\x00" in name:
        raise _bad("Podaj nazwę pilota.")
    return name


def create_router(host: Any) -> APIRouter:
    store = Store(host.data_dir)
    router = APIRouter()

    def editable(actor: Any, pilot: dict[str, Any]) -> bool:
        return host.can_edit(actor, pilot["owner_id"])

    def visible(actor: Any, pilot: dict[str, Any]) -> bool:
        return host.can_view(actor, pilot["id"], pilot["owner_id"], pilot["visibility"])

    def public(actor: Any, pilot: dict[str, Any], *, layout: bool = False) -> dict[str, Any]:
        out = {
            "id": pilot["id"],
            "name": pilot["name"],
            "owner_id": pilot["owner_id"],
            "owner_name": pilot["created_by"],
            "visibility": pilot["visibility"],
            "theme": pilot["theme"],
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

    def found(actor: Any, pilot_id: str) -> dict[str, Any]:
        pilot = store.get(pilot_id)
        if pilot is None or not visible(actor, pilot):
            raise NotFound("pilot", pilot_id)
        return pilot

    def owned(actor: Any, pilot_id: str) -> dict[str, Any]:
        pilot = found(actor, pilot_id)
        if not editable(actor, pilot):
            raise Forbidden("Tego pilota zmienia tylko właściciel albo administrator.")
        return pilot

    @router.get("/pilots")
    async def listing(actor: Any = Depends(host.current_user)) -> dict[str, Any]:
        return {"items": [public(actor, p) for p in store.all() if visible(actor, p)]}

    @router.post("/pilots", status_code=201)
    async def create(body: NewPilot, actor: Any = Depends(host.current_user)) -> dict[str, Any]:
        pilot = store.create(actor.user_id, actor.display_name, _name(body.name))
        return public(actor, pilot, layout=True)

    @router.get("/pilots/{pilot_id}")
    async def one(pilot_id: str, actor: Any = Depends(host.current_user)) -> dict[str, Any]:
        return public(actor, found(actor, pilot_id), layout=True)

    @router.put("/pilots/{pilot_id}")
    async def save(
        pilot_id: str, body: Change, actor: Any = Depends(host.current_user)
    ) -> dict[str, Any]:
        owned(actor, pilot_id)
        try:
            layout = validate(body.layout)
        except LayoutError as exc:
            raise _bad(str(exc)) from None
        store.save(pilot_id, _name(body.name), layout, actor.user_id, actor.display_name)
        return public(actor, found(actor, pilot_id), layout=True)

    @router.delete("/pilots/{pilot_id}", status_code=204)
    async def remove(pilot_id: str, actor: Any = Depends(host.current_user)) -> None:
        owned(actor, pilot_id)
        store.delete(pilot_id)

    # -------------------------------------------------------- udostępnianie (okno platformy)

    async def get_shared(pilot_id: str) -> dict[str, Any] | None:
        pilot = store.get(pilot_id)
        if pilot is None:
            return None
        return {k: pilot[k] for k in ("owner_id", "name", "visibility")}

    async def set_visibility(pilot_id: str, visibility: str) -> None:
        store.set_visibility(pilot_id, visibility)

    router.share_kinds = {  # type: ignore[attr-defined]
        "pilot": {"label": "pilot", "get": get_shared, "set_visibility": set_visibility}
    }
    return router
