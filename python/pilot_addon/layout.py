# SPDX-License-Identifier: Apache-2.0
"""Układ pilota: wiersze, w wierszu od 1 do 6 kolumn, w kolumnie elementy. Sprawdzenie i normalizacja.

``action`` elementu to ``None`` albo jedno z trzech: start procesu (``process``), narzędzie serwera MCP ze stałymi
argumentami (``mcp``) albo agentem z poleceniem (``agent``). Tu sprawdzamy sam kształt, dostęp sprawdza ``actions``.
"""

from __future__ import annotations

import json
import re
import string
from typing import Any

MAX_ROWS = 30
MAX_COLUMNS = 6
MAX_COLUMN_ELEMENTS = 12
MAX_LABEL = 24
#: ile znaków JSON mogą mieć stałe wartości procesu albo argumenty narzędzia
MAX_ARGUMENTS = 8000
MAX_INPUT = 4000
MAX_PROMPT = 4000
#: opis przycisku dla człowieka i agenta
MAX_DESCRIPTION = 300
ID = re.compile(r"^[A-Za-z0-9_-]{1,40}$")

#: rodzaj elementu → dozwolone wartości (``None``: element bez wartości)
VALUES: dict[str, tuple[str, ...] | None] = {
    "arrow": ("up", "down", "left", "right"),
    "letter": tuple(string.ascii_uppercase),
    "fn": tuple(str(n) for n in range(1, 13)),
    "digit": tuple(str(n) for n in range(10)),
    "space": None,
    "tab": None,
    "enter": None,
    "esc": None,
    "button": None,
}
#: każda wartość tych rodzajów występuje w pilocie najwyżej raz
UNIQUE = ("arrow", "letter")
ICONS = (
    "",
    "play",
    "pause",
    "stop",
    "power",
    "home",
    "back",
    "refresh",
    "search",
    "mail",
    "bell",
    "star",
    "heart",
    "check",
    "close",
    "plus",
    "minus",
    "upload",
    "download",
    "printer",
    "light",
    "lock",
    "volume",
    "mic",
    "camera",
)


class LayoutError(ValueError):
    pass


def _list(value: Any, limit: int, message: str) -> list[Any]:
    if not isinstance(value, list) or len(value) > limit:
        raise LayoutError(message)
    return value


def _node(value: Any, seen: set[str]) -> tuple[dict[str, Any], str]:
    if not isinstance(value, dict):
        raise LayoutError("Układ pilota ma zły format.")
    ident = value.get("id")
    if not isinstance(ident, str) or not ID.match(ident) or ident in seen:
        raise LayoutError("Każda część układu potrzebuje własnego identyfikatora.")
    seen.add(ident)
    return value, ident


def _ref(action: dict[str, Any], key: str, message: str) -> str:
    value = action.get(key)
    if not isinstance(value, str) or not value or len(value) > 200 or "\x00" in value:
        raise LayoutError(message)
    return value


def _values(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise LayoutError("Argumenty akcji mają zły format.")
    try:
        text = json.dumps(value, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise LayoutError("Argumenty akcji mają zły format.") from None
    if len(text) > MAX_ARGUMENTS or "\\u0000" in text:
        raise LayoutError(f"Argumenty akcji mogą mieć najwyżej {MAX_ARGUMENTS} znaków.")
    return value


def _text(value: Any, limit: int, message: str) -> str:
    if not isinstance(value, str) or len(value) > limit or "\x00" in value:
        raise LayoutError(message)
    return value.strip()


def _action(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise LayoutError("Akcja przycisku ma zły format.")
    kind = value.get("type")
    if kind == "process":
        return {
            "type": kind,
            "process_id": _ref(value, "process_id", "Wybierz proces dla przycisku."),
            "values": _values(value.get("values", {})),
            "input": _text(
                value.get("input", ""),
                MAX_INPUT,
                f"Tekst wejściowy może mieć najwyżej {MAX_INPUT} znaków.",
            ),
        }
    if kind == "agent":
        message = f"Wpisz polecenie, najwyżej {MAX_PROMPT} znaków."
        prompt = _text(value.get("prompt", ""), MAX_PROMPT, message)
        if not prompt:
            raise LayoutError(message)
        return {
            "type": kind,
            "agent_id": _ref(value, "agent_id", "Wybierz agenta dla przycisku."),
            "prompt": prompt,
        }
    if kind != "mcp":
        raise LayoutError("Nieznany rodzaj akcji.")
    return {
        "type": kind,
        "server_id": _ref(value, "server_id", "Wybierz serwer MCP dla przycisku."),
        "tool": _ref(value, "tool", "Wybierz narzędzie dla przycisku."),
        "arguments": _values(value.get("arguments", {})),
    }


def _element(value: Any, seen: set[str], used: set[tuple[str, str]]) -> dict[str, Any]:
    element, ident = _node(value, seen)
    kind = element.get("type")
    if not isinstance(kind, str) or kind not in VALUES:
        raise LayoutError("Nieznany rodzaj elementu.")
    out: dict[str, Any] = {
        "id": ident,
        "type": kind,
        "action": _action(element.get("action")),
    }
    allowed = VALUES[kind]
    if allowed is not None:
        chosen = element.get("value")
        if not isinstance(chosen, str) or chosen not in allowed:
            raise LayoutError("Element ma niedozwoloną wartość.")
        if kind in UNIQUE:
            if (kind, chosen) in used:
                name = "Ta strzałka" if kind == "arrow" else f"Litera {chosen}"
                raise LayoutError(f"{name} jest już na pilocie. Wybierz inną.")
            used.add((kind, chosen))
        out["value"] = chosen
    if kind == "button":
        label = element.get("label", "")
        icon = element.get("icon", "")
        if (
            not isinstance(label, str)
            or len(label.strip()) > MAX_LABEL
            or "\x00" in label
        ):
            raise LayoutError(f"Napis przycisku może mieć najwyżej {MAX_LABEL} znaków.")
        if not isinstance(icon, str) or icon not in ICONS:
            raise LayoutError("Nieznana ikona przycisku.")
        if not label.strip() and not icon:
            raise LayoutError("Własny przycisk potrzebuje napisu albo ikony.")
        out["label"] = label.strip()
        out["icon"] = icon
    message = f"Opis przycisku może mieć najwyżej {MAX_DESCRIPTION} znaków."
    if description := _text(element.get("description", ""), MAX_DESCRIPTION, message):
        out["description"] = description
    return out


def validate(layout: Any) -> dict[str, Any]:
    """Zwraca czysty układ (bez nieznanych pól) albo zgłasza ``LayoutError`` z komunikatem dla człowieka."""
    if not isinstance(layout, dict):
        raise LayoutError("Układ pilota ma zły format.")
    seen: set[str] = set()
    used: set[tuple[str, str]] = set()
    rows = []
    for raw_row in _list(
        layout.get("rows"), MAX_ROWS, f"Pilot może mieć najwyżej {MAX_ROWS} wierszy."
    ):
        row, row_id = _node(raw_row, seen)
        message = f"Wiersz ma od 1 do {MAX_COLUMNS} kolumn."
        raw_columns = _list(row.get("columns"), MAX_COLUMNS, message)
        if not raw_columns:
            raise LayoutError(message)
        columns = []
        for raw_column in raw_columns:
            column, column_id = _node(raw_column, seen)
            elements = _list(
                column.get("elements"),
                MAX_COLUMN_ELEMENTS,
                f"W kolumnie mieści się najwyżej {MAX_COLUMN_ELEMENTS} elementów.",
            )
            columns.append(
                {
                    "id": column_id,
                    "elements": [_element(e, seen, used) for e in elements],
                }
            )
        rows.append({"id": row_id, "columns": columns})
    return {"rows": rows}


def elements(layout: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for r in layout["rows"] for c in r["columns"] for e in c["elements"]]


def count_elements(layout: dict[str, Any]) -> int:
    return len(elements(layout))
