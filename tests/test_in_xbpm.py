# SPDX-License-Identifier: Apache-2.0
"""Od początku do końca w XBPM: instalacja paczki, uprawnienia, unikalność i udostępnianie.

Uruchomienie z katalogu ``backend`` XBPM, po ``npm run pack`` tutaj:
``.venv/Scripts/python -m pytest ../../xbpm-pilot/tests/test_in_xbpm.py -c pyproject.toml --rootdir=. -p tests.fixtures --timeout=120``
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("modules.addons", reason="test działa tylko w środowisku XBPM")

from modules import identity
from modules.identity import sessions

PACKAGE = Path(__file__).resolve().parents[1] / "dist" / "xbpm-pilot.zip"
PASSWORD = "Atrapa-Testowa#3x9-test"  # noqa: S105
ACCOUNTS = {
    "szef": ["administrator"],
    "ola": ["executor"],
    "olek": ["executor"],
    "ula": ["executor"],
}


def button(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "type": kind, "action": None, **extra}


def layout(*elements: dict[str, Any]) -> dict[str, Any]:
    return {"rows": [{"id": "r1", "columns": [{"id": "c1", "elements": list(elements)}]}]}


async def people(client: Any, container: Any) -> dict[str, dict[str, Any]]:
    async with container.db.sessionmaker() as s:
        for username, roles in ACCOUNTS.items():
            user = await identity.service.create_user(s, username, username.title(), roles)
            await sessions.set_password(s, user, PASSWORD)
        await s.commit()
    container.settings.auth_enabled = True
    out = {}
    for username in ACCOUNTS:
        body = {"username": username, "password": PASSWORD, "bearer": True}
        token = (await client.post("/api/auth/login", json=body)).json()["token"]
        head = {"Authorization": f"Bearer {token}"}
        client.cookies.clear()
        me = (await client.get("/api/me", headers=head)).json()
        out[username] = {"headers": head, "id": me["id"]}
    return out


async def test_whole_flow(client: Any, container: Any, settings: Any, tmp_path: Path) -> None:
    settings.data_dir = str(tmp_path / "var")
    who = await people(client, container)
    szef, ola, olek, ula = (who[n]["headers"] for n in ACCOUNTS)

    package = PACKAGE.read_bytes()
    assert (
        await client.post("/api/addons/upload", content=package, headers=ola)
    ).status_code == 403
    installed = await client.post("/api/addons/upload", content=package, headers=szef)
    assert installed.status_code == 200, installed.text
    assert installed.json()["menu"] == {
        "label": "Pilot",
        "after": "/tasks",
        "nested": False,
        "icon": "remote",
    }
    listed = (await client.get("/api/addons", headers=ola)).json()["installed"]
    assert [a["id"] for a in listed] == ["pilot"]
    script = await client.get("/api/addons/pilot/web/index.js", headers=ola)
    assert script.status_code == 200

    base = "/api/x/pilot/pilots"
    assert (await client.get(base)).status_code == 401
    assert (await client.post(base, json={"name": "  "}, headers=ola)).status_code == 422
    created = await client.post(base, json={"name": "Salon"}, headers=ola)
    assert created.status_code == 201, created.text
    one = f"{base}/{created.json()['id']}"
    assert created.json()["layout"] == {"rows": []} and created.json()["editable"] is True

    good = layout(
        button("a", "arrow", value="up"), button("b", "letter", value="K"), button("c", "esc")
    )
    saved = await client.put(one, json={"name": "Salon", "layout": good}, headers=ola)
    assert saved.status_code == 200, saved.text
    assert saved.json()["buttons"] == 3 and saved.json()["layout"] == good
    for twice in (
        layout(button("a", "arrow", value="up"), button("b", "arrow", value="up")),
        layout(button("a", "letter", value="K"), button("b", "letter", value="K")),
    ):
        refused = await client.put(one, json={"name": "Salon", "layout": twice}, headers=ola)
        assert refused.status_code == 422 and "już na pilocie" in refused.text
    assert (await client.get(one, headers=ola)).json()["layout"] == good

    # prywatny pilot: inni go nie widzą, administrator widzi i może zmienić
    assert (await client.get(base, headers=olek)).json()["items"] == []
    assert (await client.get(one, headers=olek)).status_code == 404
    assert (await client.delete(one, headers=olek)).status_code == 404
    assert (await client.get(one, headers=szef)).json()["editable"] is True

    # udostępnienie osobie i grupie oknem platformy
    share = f"/api/sharing/x.pilot.pilot/{created.json()['id']}"
    assert (await client.get(share, headers=olek)).status_code == 404
    done = await client.put(f"{share}/users", json={"user_ids": [who["olek"]["id"]]}, headers=ola)
    assert done.status_code == 200, done.text
    group = await client.post(
        "/api/groups", json={"name": "Dyżur", "user_ids": [who["ula"]["id"]]}, headers=szef
    )
    assert group.status_code == 201, group.text
    group_id = group.json()["id"]
    done = await client.put(f"{share}/groups", json={"group_ids": [group_id]}, headers=ola)
    assert done.status_code == 200, done.text

    for head in (olek, ula):
        seen = await client.get(one, headers=head)
        assert seen.status_code == 200, seen.text
        assert seen.json()["editable"] is False
        assert (
            await client.put(one, json={"name": "X", "layout": good}, headers=head)
        ).status_code == 403
        assert (await client.delete(one, headers=head)).status_code == 403
        assert (
            await client.put(f"{share}/users", json={"user_ids": []}, headers=head)
        ).status_code == 403

    # publiczny widzą wszyscy
    await client.put(f"{share}/users", json={"user_ids": []}, headers=ola)
    await client.put(f"{share}/groups", json={"group_ids": []}, headers=ola)
    assert (await client.get(one, headers=olek)).status_code == 404
    public = await client.put(f"{share}/visibility", json={"visibility": "public"}, headers=ola)
    assert public.status_code == 200, public.text
    assert [p["name"] for p in (await client.get(base, headers=olek)).json()["items"]] == ["Salon"]

    # dane przetrwają usunięcie i ponowną instalację
    assert (await client.delete("/api/addons/pilot", headers=szef)).status_code == 204
    assert (
        await client.post("/api/addons/upload", content=package, headers=szef)
    ).status_code == 200
    assert (await client.get(one, headers=ola)).json()["layout"] == good
    assert (await client.delete(one, headers=ola)).status_code == 204
    assert (await client.get(base, headers=ola)).json()["items"] == []
