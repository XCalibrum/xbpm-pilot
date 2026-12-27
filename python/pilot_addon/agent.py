# SPDX-License-Identifier: Apache-2.0
"""Narzędzia dla agentów XBPM (``router.agent_tools``): zarządzanie pilotami z prawami użytkownika przebiegu.

XBPM dokłada tożsamość, strażnika rozmowy przewodnika, limit i audyt. Tu są reguły pilota:

- te narzędzia nie naciskają przycisków. Naciskanie daje osobny serwer MCP pilota (``mcp.py``), który właściciel
  udostępnia w interfejsie, a agent nie udostępnia go sam,
- nowa albo zmieniona akcja wymaga, żeby użytkownik sam miał dostęp do celu (jak w edytorze),
- przebieg, który czytał dane spoza firmy, nie ustawia i nie zmienia przycisków z akcją. Potem naciska je człowiek,
  więc obca treść mogłaby ominąć barierę jego ręką.
"""

from __future__ import annotations

import copy
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from app.core.errors import DomainError
from app.core.redaction import redact
from pilot_addon.layout import (
    ICONS,
    MAX_COLUMN_ELEMENTS,
    MAX_COLUMNS,
    MAX_LABEL,
    MAX_PROMPT,
    MAX_ROWS,
    UNIQUE,
    VALUES,
    elements,
)

LINK = "/addons/pilot/{}"
#: cały układ i tak sprawdza ``validate``, tu tylko rozsądny rozmiar strony
PAGE = 50


@dataclass(frozen=True)
class Pilots:
    """Te same funkcje, z których korzystają trasy HTTP (``api.create_router``)."""

    store: Any
    public: Callable[..., dict[str, Any]]
    opened: Callable[..., Any]
    visible: Callable[[Any, dict[str, Any]], bool]
    found: Callable[[Any, str], dict[str, Any]]
    owned: Callable[[Any, str], dict[str, Any]]
    checked: Callable[..., Any]
    named: Callable[[str], str]
    #: udostępnienie agentom (``mcp.Sharing``): po zmianie i usunięciu pilota
    sharing: Any


def _bad(message: str) -> DomainError:
    return DomainError("pilot.invalid", message, status_code=422)


def _text(args: dict[str, Any], key: str, default: str = "") -> str:
    value = args.get(key)
    if value is None:
        return default
    if not isinstance(value, str):
        raise _bad(f"Pole „{key}” musi być tekstem.")
    return value


def _page(args: dict[str, Any]) -> tuple[int, int]:
    try:
        limit, offset = int(args.get("limit") or 20), int(args.get("offset") or 0)
    except (TypeError, ValueError):
        raise _bad("Pola „limit” i „offset” muszą być liczbami.") from None
    return max(1, min(limit, PAGE)), max(0, offset)


def keep_actions(raw: Any, before: dict[str, Any]) -> Any:
    """Element bez pola ``action`` zachowuje swoją akcję, ``null`` ją usuwa. Akcja odesłana tak, jak pokazał ją
    ``get`` (z ukrytymi sekretami), też zostaje bez zmian."""
    old = {e["id"]: e["action"] for e in elements(before) if e["action"]}
    described = {
        e["id"]: e["description"] for e in elements(before) if e.get("description")
    }
    out = copy.deepcopy(raw)
    try:
        found = [e for r in out["rows"] for c in r["columns"] for e in c["elements"]]
        for element in found:
            if "description" not in element and element.get("id") in described:
                element["description"] = described[element["id"]]
            action = old.get(element.get("id"))
            if action and (
                "action" not in element or element["action"] == redact(action)
            ):
                element["action"] = action
    except (KeyError, TypeError, AttributeError):
        pass  # zły kształt zgłosi ``validate``
    return out


def _bound(layout: dict[str, Any]) -> list[str]:
    """Przyciski z akcją razem z tym, co człowiek na nich widzi."""
    return sorted(
        json.dumps(e, sort_keys=True) for e in elements(layout) if e["action"]
    )


def _ensure_trusted(
    foreign: bool, before: dict[str, Any], after: dict[str, Any]
) -> None:
    if foreign and _bound(before) != _bound(after):
        raise DomainError(
            "pilot.foreign_data",
            "Ta rozmowa czytała dane spoza firmy, więc nie ustawiasz i nie zmieniasz przycisków z akcją (ani ich "
            "napisów). Układ bez zmian w tych przyciskach możesz zapisać. Akcje ustawi człowiek w edytorze pilota.",
            status_code=403,
        )


def schema() -> dict[str, Any]:
    """Opis układu i akcji dla agenta (odpowiednik ``builder_get_schema``)."""
    return {
        "layout": {
            "rows": [
                {
                    "id": "r1",
                    "columns": [
                        {
                            "id": "c1",
                            "elements": [
                                {
                                    "id": "e1",
                                    "type": "button",
                                    "label": "Raport",
                                    "icon": "play",
                                    "action": {
                                        "type": "process",
                                        "process_id": "<id procesu>",
                                        "values": {"<klucz pola startu>": "wartość"},
                                        "input": "",
                                    },
                                },
                                {
                                    "id": "e2",
                                    "type": "arrow",
                                    "value": "up",
                                    "action": None,
                                },
                            ],
                        }
                    ],
                }
            ]
        },
        "rules": [
            f"Najwyżej {MAX_ROWS} wierszy, wiersz ma od 1 do {MAX_COLUMNS} kolumn, kolumna najwyżej "
            f"{MAX_COLUMN_ELEMENTS} elementów.",
            "Każdy wiersz, kolumna i element ma własne id (litery, cyfry, „_” i „-”, do 40 znaków).",
            f"Rodzaje {' i '.join(UNIQUE)} nie powtarzają tej samej wartości w pilocie.",
            f"Rodzaj button potrzebuje label (do {MAX_LABEL} znaków) albo icon.",
            "W update pole layout zastępuje cały układ. Element bez pola action zachowuje swoją akcję, a null ją "
            "usuwa.",
            "Akcję może mieć każdy element. Zapiszesz tylko cel, który użytkownik sam może uruchomić (listę daje "
            "builder_pilot_targets).",
            "Nie wpisuj haseł, kluczy ani tokenów do argumentów i poleceń.",
            "Tymi narzędziami przycisków nie naciskasz. Naciska człowiek albo agent, który ma serwer MCP pilota "
            "udostępnionego przez właściciela.",
            "Pole description elementu (do 300 znaków) mówi człowiekowi i agentowi, co robi przycisk. Uzupełniaj je.",
        ],
        "element_types": {k: list(v) if v else None for k, v in VALUES.items()},
        "icons": [i for i in ICONS if i],
        "actions": {
            "process": {
                "type": "process",
                "process_id": "id",
                "values": {},
                "input": "tekst",
            },
            "mcp": {"type": "mcp", "server_id": "id", "tool": "nazwa", "arguments": {}},
            "agent": {
                "type": "agent",
                "agent_id": "id",
                "prompt": f"polecenie dla agenta, do {MAX_PROMPT} znaków",
            },
        },
    }


def agent_tools(host: Any, pilots: Pilots) -> dict[str, Any]:
    store = pilots.store

    async def listing(call: Any, args: dict[str, Any]) -> Any:
        needle = _text(args, "q").strip().lower()
        limit, offset = _page(args)
        rows = [
            p
            for p in store.all()
            if pilots.visible(call.actor, p) and needle in p["name"].lower()
        ]
        keys = (
            "id",
            "name",
            "owner_name",
            "visibility",
            "editable",
            "buttons",
            "updated_at",
        )
        items = []
        for pilot in rows[offset : offset + limit]:
            shown = pilots.public(call.actor, pilot)
            items.append(
                {**{k: shown[k] for k in keys}, "link": LINK.format(pilot["id"])}
            )
        return {"items": items, "total": len(rows)}

    async def get(call: Any, args: dict[str, Any]) -> Any:
        pilot = pilots.found(call.actor, _text(args, "id"))
        out = await pilots.opened(call.session, call.actor, pilot)
        for element in elements(out["layout"]):
            if element["action"]:
                element["action"] = redact(element["action"])
        return {**out, "link": LINK.format(pilot["id"])}

    async def get_schema(_call: Any, _args: dict[str, Any]) -> Any:
        return schema()

    async def targets(call: Any, args: dict[str, Any]) -> Any:
        kind, needle = _text(args, "kind"), _text(args, "q")[:100]
        item_id = _text(args, "id")
        limit, offset = _page(args)
        s, actor = call.session, call.actor
        if kind == "process":
            if item_id:
                return await host.process(s, actor, item_id) or {
                    "error": "Brak dostępu."
                }
            return await host.processes(s, actor, q=needle, limit=limit, offset=offset)
        if kind == "agent":
            return await host.agents(s, actor, q=needle, limit=limit, offset=offset)
        if kind == "server":
            return await host.mcp_servers(
                s, actor, q=needle, limit=limit, offset=offset
            )
        if kind == "tool":
            server = await host.mcp_tools(s, actor, item_id)
            if server is None:
                raise _bad("Podaj id serwera MCP, do którego użytkownik ma dostęp.")
            rows = [
                t
                for t in server["tools"]
                if needle.lower() in f"{t['name']} {t.get('description') or ''}".lower()
            ]
            return {"items": rows[offset : offset + limit], "total": len(rows)}
        raise _bad("Pole „kind” to process, agent, server albo tool.")

    async def write(
        call: Any, pilot: dict[str, Any] | None, args: dict[str, Any]
    ) -> tuple[str, dict[str, Any]]:
        """Nazwa i układ po wszystkich sprawdzeniach, zanim cokolwiek się zapisze."""
        name = pilots.named(_text(args, "name", pilot["name"] if pilot else ""))
        before = pilot["layout"] if pilot else {"rows": []}
        raw = args.get("layout")
        if raw is None:
            return name, before
        layout = await pilots.checked(
            call.session, call.actor, before, keep_actions(raw, before)
        )
        _ensure_trusted(call.foreign, before, layout)
        return name, layout

    async def store_it(
        call: Any, pilot_id: str, name: str, layout: dict[str, Any]
    ) -> Any:
        actor = call.actor
        store.save(pilot_id, name, layout, actor.user_id, actor.display_name)
        await pilots.sharing.refresh(call.session, actor, pilot_id)
        return {
            "id": pilot_id,
            "name": name,
            "buttons": len(elements(layout)),
            "link": LINK.format(pilot_id),
        }

    async def create(call: Any, args: dict[str, Any]) -> Any:
        name, layout = await write(call, None, args)
        call.actor.require("remote.manage")
        pilot = store.create(call.actor.user_id, call.actor.display_name, name)
        return await store_it(call, pilot["id"], name, layout)

    async def update(call: Any, args: dict[str, Any]) -> Any:
        pilot = pilots.owned(call.actor, _text(args, "id"))
        return await store_it(call, pilot["id"], *await write(call, pilot, args))

    async def delete(call: Any, args: dict[str, Any]) -> Any:
        pilot = pilots.owned(call.actor, _text(args, "id"))
        await pilots.sharing.drop(call.session, call.actor, pilot)
        store.delete(pilot["id"])
        return {"deleted": True, "type": "pilot", "id": pilot["id"]}

    text = {"type": "string"}
    number = {"type": "integer"}
    ident = {"id": {**text, "description": "id pilota"}}
    body = {
        "name": text,
        "layout": {
            "type": "object",
            "description": "układ, opis daje builder_pilot_get_schema",
        },
    }

    def tool(
        name: str,
        description: str,
        run: Any,
        properties: dict[str, Any],
        required: tuple[str, ...] = (),
        effect: str = "",
    ) -> dict[str, Any]:
        return {
            "name": name,
            "description": description,
            "input_schema": {
                "type": "object",
                "properties": properties,
                "required": list(required),
                "additionalProperties": False,
            },
            "run": run,
            "effect": effect,
            "link": LINK,
        }

    return {
        #: pilot to ekran (pages), który uruchamia procesy (processes)
        "scopes": ["pages", "processes"],
        "tools": [
            tool(
                "list",
                "Piloty (dodatek Pilot, ekrany z przycisków) widoczne dla użytkownika: strona z szukaniem po nazwie.",
                listing,
                {"q": text, "limit": number, "offset": number},
            ),
            tool(
                "get",
                "Jeden pilot: układ i to, co uruchamia każdy przycisk dla tego użytkownika.",
                get,
                ident,
                ("id",),
            ),
            tool(
                "get_schema",
                "Schemat układu i akcji pilota z przykładem. Wywołaj przed tworzeniem i zmianą układu.",
                get_schema,
                {},
            ),
            tool(
                "targets",
                "Co może uruchomić przycisk: procesy (kind=process, z id oddaje pola startu), serwery MCP "
                "(kind=server) i narzędzia serwera ze schematem argumentów (kind=tool, id serwera).",
                targets,
                {
                    "kind": {**text, "enum": ["process", "server", "tool"]},
                    "id": text,
                    "q": text,
                    "limit": number,
                    "offset": number,
                },
                ("kind",),
            ),
            tool(
                "create",
                "Tworzy pilota (prywatnego, właścicielem jest użytkownik). Może od razu dostać układ z akcjami.",
                create,
                body,
                ("name",),
                "create",
            ),
            tool(
                "save",
                "Zmienia pilota: nazwę, motyw albo cały układ z akcjami. Tylko właściciel albo administrator.",
                update,
                {**ident, **body},
                ("id",),
                "update",
            ),
            tool(
                "delete",
                "Usuwa pilota utworzonego w tej rozmowie.",
                delete,
                ident,
                ("id",),
                "delete",
            ),
        ],
    }
