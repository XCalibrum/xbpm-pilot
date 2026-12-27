# SPDX-License-Identifier: Apache-2.0
"""Trasy dla aplikacji (XBPM Desktop, PWA, telefon): ``/api/ext/v1/addons/pilot/...``.

XBPM sprawdza token, zakres ``pilots.use`` i uprawnienie ``remote.view``, a osobę daje ``host.client_actor``.
Tu nie ma układania ani zapisu. Aplikacja dostaje przyciski z opisem tego, co uruchamiają, bez identyfikatorów
z akcji, a przy naciśnięciu przysyła tylko przycisk i odcisk akcji, którą człowiek widział.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.core.errors import NotFound
from pilot_addon.actions import Actions
from pilot_addon.layout import count_elements, elements
from pilot_addon.store import Store


class ClientPress(BaseModel):
    model_config = ConfigDict(extra="forbid")

    element_id: str = Field(max_length=40)
    #: ``action.key`` przycisku z ``GET pilots/{id}``, wymagany
    seen: str = Field(min_length=1, max_length=64)


def client_router(
    host: Any,
    store: Store,
    visible: Callable[[Any, dict[str, Any]], bool],
    found: Callable[[Any, str], dict[str, Any]],
    press: Callable[..., Awaitable[dict[str, Any]]],
) -> APIRouter:
    router = APIRouter()
    actor_of = Depends(host.client_actor)
    session = Depends(host.db_session)

    def brief(pilot: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": pilot["id"],
            "name": pilot["name"],
            "owner_name": pilot["created_by"],
            "buttons": count_elements(pilot["layout"]),
            "updated_at": pilot["updated_at"],
        }

    @router.get("/pilots")
    async def listing(
        q: str = Query(default="", max_length=100),
        offset: int = Query(default=0, ge=0),
        limit: int = Query(default=50, ge=1, le=200),
        actor: Any = actor_of,
    ) -> dict[str, Any]:
        needle = q.strip().casefold()
        rows = [
            p
            for p in store.all()
            if needle in p["name"].casefold() and visible(actor, p)
        ]
        rows.sort(key=lambda p: p["name"].casefold())
        return {
            "items": [brief(p) for p in rows[offset : offset + limit]],
            "total": len(rows),
        }

    @router.get("/pilots/{pilot_id}")
    async def one(
        pilot_id: str, actor: Any = actor_of, s: Any = session
    ) -> dict[str, Any]:
        pilot = found(actor, pilot_id)
        actions = Actions(host, s, actor)
        for element in elements(pilot["layout"]):  # świeża kopia z bazy
            if element["action"]:
                element["action"] = await actions.describe(element["action"])
        return {**brief(pilot), "rows": pilot["layout"]["rows"]}

    @router.post("/pilots/{pilot_id}/press")
    async def pressed(
        pilot_id: str, body: ClientPress, actor: Any = actor_of, s: Any = session
    ) -> dict[str, Any]:
        return await press(s, actor, pilot_id, body.element_id, body.seen)

    @router.get("/activity/process/{run_id}")
    async def process_activity(
        run_id: str, actor: Any = actor_of, s: Any = session
    ) -> dict[str, Any]:
        activity = await host.process_activity(s, actor, run_id)
        if activity is None:
            raise NotFound("przebieg procesu", run_id)
        return dict(activity)

    @router.get("/activity/agent/{run_id}")
    async def agent_activity(
        run_id: str, actor: Any = actor_of, s: Any = session
    ) -> dict[str, Any]:
        activity = await host.agent_activity(s, actor, run_id)
        if activity is None:
            raise NotFound("uruchomienie", run_id)
        return dict(activity)

    return router
