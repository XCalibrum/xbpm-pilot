# SPDX-License-Identifier: Apache-2.0
"""Pilot jako serwer MCP: każdy przycisk z akcją to narzędzie, do tego opis pilota i stan uruchomienia.

Serwer powstaje, gdy właściciel udostępni pilota agentom. Narzędzia XBPM czyta z zapisanego pilota przy każdym
przebiegu, więc zmiany przycisków widać bez wykrywania. Naciśnięcie idzie tą samą drogą co kliknięcie człowieka
(``press_stored``), z prawami osoby, która uruchomiła agenta. Narzędzia przycisków nie mają argumentów, bo wszystko,
co uruchamiają, jest zapisane w pilocie.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
import unicodedata
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.errors import DomainError
from pilot_addon.actions import Actions, fingerprint
from pilot_addon.layout import elements
from pilot_addon.store import Store

log = logging.getLogger(__name__)

SERVER_NAME = "Pilot: {}"
BUTTONS = "buttons"
STATUS = "status"
NO_ARGUMENTS = {"type": "object", "properties": {}, "additionalProperties": False}

_ARROWS = {
    "up": ("gora", "Strzałka w górę"),
    "down": ("dol", "Strzałka w dół"),
    "left": ("lewo", "Strzałka w lewo"),
    "right": ("prawo", "Strzałka w prawo"),
}
_PLAIN = {"space": "Spacja", "tab": "Tab", "enter": "Enter", "esc": "Esc"}
_KINDS = {
    "process": "uruchamia zapisany proces",
    "mcp": "wywołuje zapisane narzędzie serwera MCP",
    "agent": "uruchamia zapisanego agenta z poleceniem",
}


def face(element: dict[str, Any]) -> str:
    """Nazwa przycisku, jaką widzi człowiek."""
    kind, value = element["type"], element.get("value", "")
    if kind == "arrow":
        return _ARROWS[value][1]
    if kind == "letter":
        return f"Litera {value}"
    if kind == "digit":
        return f"Cyfra {value}"
    if kind == "fn":
        return f"F{value}"
    if kind == "button":
        return str(element.get("label") or element.get("icon") or "Przycisk")
    return _PLAIN[kind]


def _slug(text: str) -> str:
    plain = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    ascii_text = plain.encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", ascii_text).strip("_")[:30].strip("_")


def tool_name(element: dict[str, Any]) -> str:
    """Czytelna nazwa z tego, co na przycisku, z końcówką od jego identyfikatora: nie przejdzie na inny przycisk."""
    text = face(element)
    if element["type"] == "arrow":
        text = f"strzalka {_ARROWS[element['value']][0]}"
    tail = hashlib.sha256(element["id"].encode()).hexdigest()[:4]
    return f"{_slug(text) or 'przycisk'}_{tail}"


def _pressed_key(element: dict[str, Any]) -> str:
    text = json.dumps(
        [face(element), element["action"]], sort_keys=True, ensure_ascii=False
    )
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _sentence(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else f"{text}."


def _does(action: dict[str, Any], target: str) -> str:
    kind = action["type"]
    if not target:
        return _KINDS[kind]
    if kind == "process":
        return f"uruchamia proces „{target}” z zapisanymi wartościami"
    if kind == "agent":
        return f"uruchamia agenta „{target}” z zapisanym poleceniem"
    return f"wywołuje narzędzie „{target}” ze stałymi argumentami"


def _button_tool(
    pilot: dict[str, Any], element: dict[str, Any], target: str
) -> dict[str, Any]:
    name = face(element)
    text = _sentence(element.get("description") or name)
    does = _does(element["action"], target)
    return {
        "name": tool_name(element),
        "description": f"{text} Naciska przycisk „{name}” pilota „{pilot['name']}”: {does}.",
        "input_schema": NO_ARGUMENTS,
        "read_only": False,
        "key": _pressed_key(element),
    }


def _read_tools(pilot: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {
            "name": BUTTONS,
            "description": f"Co jest na pilocie „{pilot['name']}”: każdy przycisk, jego opis, co uruchamia i jakie "
            "narzędzie go naciska.",
            "input_schema": NO_ARGUMENTS,
            "read_only": True,
            "key": "",
        },
        {
            "name": STATUS,
            "description": "Stan i wynik procesu (run_id) albo agenta (agent_run_id) uruchomionego przyciskiem. Praca "
            "trwa w tle, więc nie pytaj w kółko bez potrzeby.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["process", "agent"]},
                    "run_id": {"type": "string"},
                },
                "required": ["kind", "run_id"],
                "additionalProperties": False,
            },
            "read_only": True,
            "key": "",
        },
    ]


def mcp_servers(
    host: Any,
    store: Store,
    visible: Callable[[Any, dict[str, Any]], bool],
    press: Callable[..., Awaitable[dict[str, Any]]],
) -> dict[str, Any]:
    """``router.mcp_servers`` (XBPM, ``addons/agent_servers.py``)."""

    def shared(pilot_id: str) -> dict[str, Any] | None:
        pilot = store.get(pilot_id)
        return pilot if pilot is not None and pilot["agents"] else None

    def bound(pilot: dict[str, Any]) -> list[dict[str, Any]]:
        return [e for e in elements(pilot["layout"]) if e["action"]]

    async def catalog(pilot_id: str) -> list[dict[str, Any]] | None:
        """Bez osoby: nazwy celów zostają ukryte."""
        pilot = shared(pilot_id)
        if pilot is None:
            return None
        return _read_tools(pilot) + [_button_tool(pilot, e, "") for e in bound(pilot)]

    async def tools(s: Any, actor: Any, pilot_id: str) -> list[dict[str, Any]]:
        """To, co ta osoba sama może nacisnąć. Kto nie widzi pilota, nie dostaje nic."""
        pilot = shared(pilot_id)
        if pilot is None or not visible(actor, pilot):
            return []
        actions = Actions(host, s, actor)
        out = _read_tools(pilot)
        for element in bound(pilot):
            info = await actions.describe(element["action"])
            if info["available"]:
                out.append(_button_tool(pilot, element, info["target"]))
        return out

    async def described(s: Any, actor: Any, pilot: dict[str, Any]) -> dict[str, Any]:
        actions = Actions(host, s, actor)
        out = []
        for element in elements(pilot["layout"]):
            item: dict[str, Any] = {
                "button": face(element),
                "description": element.get("description", ""),
            }
            if element["action"]:
                info = await actions.describe(element["action"])
                item.update(
                    kind=info["kind"],
                    available=info["available"],
                    target=info.get("target", ""),
                    details=info.get("details"),
                )
                if info["available"]:
                    item["tool"] = tool_name(element)
                else:
                    item["reason"] = info["reason"]
            out.append(item)
        return {"pilot": pilot["name"], "buttons": out}

    async def call(context: Any, pilot_id: str, name: str, args: dict[str, Any]) -> Any:
        s, actor = context.session, context.actor
        pilot = shared(pilot_id)
        if pilot is None or not visible(actor, pilot):
            raise DomainError(
                "pilot.not_shared", "Ten pilot nie jest już dostępny.", status_code=404
            )
        if name == BUTTONS:
            return await described(s, actor, pilot)
        if name == STATUS:
            read = {
                "process": host.process_activity,
                "agent": host.agent_activity,
            }.get(str(args.get("kind")))
            found = read and await read(s, actor, str(args.get("run_id") or ""))
            if not found:
                raise DomainError(
                    "pilot.no_run", "Nie ma takiego uruchomienia.", status_code=404
                )
            return found
        element = next((e for e in bound(pilot) if tool_name(e) == name), None)
        if element is None:
            raise DomainError(
                "pilot.changed", "Tego przycisku już nie ma.", status_code=409
            )
        done = await press(
            s, actor, pilot_id, element["id"], fingerprint(element["action"])
        )
        if not done["ok"]:
            raise DomainError("pilot.press_failed", done["error"])
        keys = ("kind", "target", "run_id", "agent_run_id", "result")
        return {k: done[k] for k in keys if k in done}

    return {"catalog": catalog, "tools": tools, "call": call}


class Sharing:
    """Udostępnienie pilota agentom: zgoda w pilocie i serwer w zakładce MCP."""

    def __init__(self, host: Any, store: Store) -> None:
        self.host, self.store = host, store
        self.supported = hasattr(host, "save_agent_server")

    async def publish(self, s: Any, actor: Any, pilot: dict[str, Any]) -> None:
        if not self.supported:
            raise DomainError(
                "pilot.old_platform",
                "Zaktualizuj XBPM, żeby udostępniać piloty agentom.",
            )
        actor.require("mcp.manage")
        before = (bool(pilot["agents"]), pilot["mcp_server_id"])
        self.store.set_agents(pilot["id"], True, pilot["mcp_server_id"])
        try:
            server_id = await self.host.save_agent_server(
                s,
                actor,
                server_id=pilot["mcp_server_id"],
                name=SERVER_NAME.format(pilot["name"]),
                item_id=pilot["id"],
            )
            await s.commit()
        except Exception:
            self.store.set_agents(pilot["id"], *before)
            raise
        self.store.set_agents(pilot["id"], True, server_id)

    async def refresh(self, s: Any, actor: Any, pilot_id: str) -> None:
        """Po zmianie pilota: nazwa i lista w zakładce MCP. Przebiegi i tak czytają pilota na bieżąco."""
        pilot = self.store.get(pilot_id)
        if not self.supported or pilot is None or not pilot["mcp_server_id"]:
            return
        try:
            alive = await self.host.refresh_agent_server(
                s,
                actor,
                pilot["mcp_server_id"],
                name=SERVER_NAME.format(pilot["name"]),
                item_id=pilot_id,
            )
            await s.commit()
        except DomainError:
            log.warning("Nie odświeżono serwera MCP pilota %s", pilot_id, exc_info=True)
            await s.rollback()
            return
        if not alive:  # ktoś usunął serwer w zakładce MCP
            self.store.set_agents(pilot_id, False, None)

    async def drop(self, s: Any, actor: Any, pilot: dict[str, Any]) -> None:
        """Najpierw zgoda (narzędzia znikają od razu), potem serwer i jego odpięcie od skilli."""
        server_id = pilot["mcp_server_id"]
        self.store.set_agents(pilot["id"], False, server_id)
        if not self.supported or not server_id:
            return
        try:
            await self.host.delete_mcp_server(s, actor, server_id)
            await s.commit()
        except DomainError:
            log.warning("Serwer MCP pilota %s zostaje", pilot["id"], exc_info=True)
            await s.rollback()
            return
        self.store.set_agents(pilot["id"], False, None)

    async def state(self, s: Any, actor: Any, pilot: dict[str, Any]) -> dict[str, Any]:
        server_id = pilot["mcp_server_id"]
        server = (
            await self.host.mcp_server(s, server_id)
            if self.supported and server_id
            else None
        )
        if pilot["agents"] and server is None:
            self.store.set_agents(pilot["id"], False, None)
        out: dict[str, Any] = {
            "supported": self.supported,
            "allowed": actor.can("mcp.manage"),
            "shared": bool(pilot["agents"]) and server is not None,
            "server_id": server["id"] if server else None,
            "name": server["name"] if server else None,
            "skills": [],
            "agents": [],
        }
        if server:
            out.update(await self.host.mcp_server_usage(s, actor, server["id"]))
        return out
