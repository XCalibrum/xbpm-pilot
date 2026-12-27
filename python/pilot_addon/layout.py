# SPDX-License-Identifier: Apache-2.0
"""Układ pilota: wiersze, w wierszu od 1 do 6 kolumn, w kolumnie elementy. Sprawdzenie i normalizacja.

``action`` elementu to miejsce na akcję (proces albo operacja MCP). Na razie zawsze ``None``.
"""

from __future__ import annotations

import re
import string
from typing import Any

MAX_ROWS = 30
MAX_COLUMNS = 6
MAX_COLUMN_ELEMENTS = 12
MAX_LABEL = 24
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


def _element(value: Any, seen: set[str], used: set[tuple[str, str]]) -> dict[str, Any]:
    element, ident = _node(value, seen)
    kind = element.get("type")
    if not isinstance(kind, str) or kind not in VALUES:
        raise LayoutError("Nieznany rodzaj elementu.")
    if element.get("action") is not None:
        raise LayoutError("Przycisk nie może jeszcze mieć akcji.")
    out: dict[str, Any] = {"id": ident, "type": kind, "action": None}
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
        if not isinstance(label, str) or len(label.strip()) > MAX_LABEL or "\x00" in label:
            raise LayoutError(f"Napis przycisku może mieć najwyżej {MAX_LABEL} znaków.")
        if not isinstance(icon, str) or icon not in ICONS:
            raise LayoutError("Nieznana ikona przycisku.")
        if not label.strip() and not icon:
            raise LayoutError("Własny przycisk potrzebuje napisu albo ikony.")
        out["label"] = label.strip()
        out["icon"] = icon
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
                {"id": column_id, "elements": [_element(e, seen, used) for e in elements]}
            )
        rows.append({"id": row_id, "columns": columns})
    return {"rows": rows}


def count_elements(layout: dict[str, Any]) -> int:
    return sum(len(c["elements"]) for r in layout["rows"] for c in r["columns"])
