# SPDX-License-Identifier: Apache-2.0
"""Sprawdzanie układu po stronie serwera (bez XBPM): ``python -m pytest tests/test_layout.py``."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))

from pilot_addon.layout import LayoutError, count_elements, validate  # noqa: E402


def layout(*elements: dict, columns: int = 1) -> dict:
    cells = [{"id": f"c{i}", "elements": list(elements) if i == 0 else []} for i in range(columns)]
    return {"rows": [{"id": "r1", "columns": cells}]}


def element(kind: str, ident: str = "e1", **extra: object) -> dict:
    return {"id": ident, "type": kind, **extra}


def test_valid_layout_is_normalised() -> None:
    clean = validate(layout(element("button", label="  Start  ", icon="play", junk=1), columns=6))
    assert clean["rows"][0]["columns"][0]["elements"] == [
        {"id": "e1", "type": "button", "action": None, "label": "Start", "icon": "play"}
    ]
    assert count_elements(clean) == 1
    assert validate({"rows": []}) == {"rows": []}


def test_digits_may_repeat() -> None:
    two = layout(element("digit", "a", value="1"), element("digit", "b", value="1"))
    assert count_elements(validate(two)) == 2


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {"rows": "x"},
        layout(columns=7),
        {"rows": [{"id": "r1", "columns": []}]},
        layout(element("arrow", "a", value="up"), element("arrow", "b", value="up")),
        layout(element("letter", "a", value="K"), element("letter", "b", value="K")),
        layout(element("letter", value="ą")),
        layout(element("fn", value="13")),
        layout(element("digit", value=5)),
        layout(element("shell")),
        layout(element("space", action={"process": "x"})),
        layout(element("button", label="", icon="")),
        layout(element("button", label="x" * 25, icon="")),
        layout(element("button", label="x", icon="<svg>")),
        layout(element("space", "r1")),
        layout(element("space", "a b")),
        layout(*[element("space", f"s{i}") for i in range(13)]),
    ],
)
def test_bad_layout_is_refused(bad: object) -> None:
    with pytest.raises(LayoutError):
        validate(bad)
