# SPDX-License-Identifier: Apache-2.0
"""Od początku do końca w XBPM: instalacja paczki, uprawnienia, unikalność i udostępnianie.

Uruchomienie z katalogu ``backend`` XBPM, po ``npm run pack`` tutaj:
``.venv/Scripts/python -m pytest ../../xbpm-pilot/tests/test_in_xbpm.py -c pyproject.toml --rootdir=. -p tests.fixtures --timeout=120``
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("modules.addons", reason="test działa tylko w środowisku XBPM")

from modules import identity
from modules.identity import sessions

PACKAGE = Path(__file__).resolve().parents[1] / "dist" / "xbpm-pilot.zip"
FAKE_MCP = Path(__file__).with_name("fake_mcp.py")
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


SCRIPT = """def main(data):
    return {"text": "Podwojone: %s" % (float(data["liczba"]) * 2)}
"""
PROCESS = {
    "name": "Podwajanie",
    "inputs": {"sections": [{"fields": [{"key": "liczba", "label": "Liczba", "type": "number"}]}]},
    "start": "licz",
    "pools": [{"id": "system", "system": True}],
    "steps": [
        {
            "id": "licz",
            "pool": "system",
            "kind": "script",
            "title": "Policz",
            "script": SCRIPT,
            "script_inputs": {"liczba": "input:liczba"},
        },
        {"id": "koniec", "pool": "system", "kind": "end", "title": "Koniec"},
    ],
    "edges": [{"id": "e1", "source": "licz", "target": "koniec", "kind": "next"}],
}


async def resources(client: Any, head: dict[str, str]) -> tuple[str, str]:
    """Proces bez AI i udawany serwer MCP, oba prywatne administratora."""
    made = await client.post("/api/processes", json={"name": "Podwajanie"}, headers=head)
    assert made.status_code == 201, made.text
    process = made.json()["id"]
    saved = await client.put(f"/api/processes/{process}", json=PROCESS, headers=head)
    assert saved.status_code == 200 and saved.json()["ready"], saved.text
    published = await client.post(f"/api/processes/{process}/publish", json={}, headers=head)
    assert published.status_code == 200, published.text
    server = await client.post(
        "/api/mcp/servers",
        json={
            "name": "Dom",
            "transport": "stdio",
            "command": sys.executable,
            "args": [str(FAKE_MCP)],
        },
        headers=head,
    )
    assert server.status_code == 201, server.text
    server_id = server.json()["id"]
    found = await client.post(f"/api/mcp/servers/{server_id}/discover", headers=head)
    assert found.status_code == 200, found.text
    return process, server_id


async def test_press_runs_the_saved_action(
    client: Any, container: Any, settings: Any, tmp_path: Path, monkeypatch: Any
) -> None:
    settings.data_dir = str(tmp_path / "var")
    who = await people(client, container)
    szef, ola, olek, ula = (who[n]["headers"] for n in ACCOUNTS)
    package = PACKAGE.read_bytes()
    assert (
        await client.post("/api/addons/upload", content=package, headers=szef)
    ).status_code == 200
    process, server = await resources(client, szef)

    asked: list[dict[str, Any]] = []
    reply = {"text": '```json\n{"room": "kuchnia", "on": false}\n```'}

    async def complete(prompt: str, system: str = "", *args: Any, **kwargs: Any) -> str:
        if kwargs.get("kind") != "addon_pilot":  # platforma sama streszcza przebiegi
            return ""
        asked.append({"prompt": prompt, "system": system, **kwargs})
        return reply["text"]

    monkeypatch.setattr(container.runs, "complete", complete)

    base = "/api/x/pilot/pilots"
    pilot = (await client.post(base, json={"name": "Dom"}, headers=ola)).json()
    one = f"{base}/{pilot['id']}"
    in_process = {"type": "process", "process_id": process, "values": {"liczba": 21}, "input": ""}
    fixed = {"type": "mcp", "server_id": server, "tool": "light", "arguments": {"room": "salon"}}
    spoken = {
        "type": "mcp_prompt",
        "server_id": server,
        "tool": "light",
        "prompt": "Zgaś w kuchni",
    }
    broken = {"type": "mcp", "server_id": server, "tool": "broken", "arguments": {}}
    buttons = layout(
        button("p", "digit", value="1", action=in_process),
        button("f", "digit", value="2", action=fixed),
        button("s", "digit", value="3", action=spoken),
        button("b", "digit", value="4", action=broken),
        button("n", "digit", value="5"),
    )
    body = {"name": "Dom", "theme": "ocean", "layout": buttons}

    # autor bez dostępu nie zapisze akcji
    refused = await client.put(one, json=body, headers=ola)
    assert refused.status_code == 403 and refused.json()["error"]["code"] == "pilot.action_denied"
    for kind, item in (("process", process), ("mcp", server)):
        shared = await client.put(
            f"/api/sharing/{kind}/{item}/users",
            json={"user_ids": [who["ola"]["id"], who["olek"]["id"]]},
            headers=szef,
        )
        assert shared.status_code == 200, shared.text
    assert (await client.put(one, json={**body, "theme": "neon"}, headers=ola)).status_code == 422
    missing = {**fixed, "tool": "nope"}
    bad = layout(button("f", "digit", value="2", action=missing))
    assert (await client.put(one, json={**body, "layout": bad}, headers=ola)).status_code == 403
    saved = await client.put(one, json=body, headers=ola)
    assert saved.status_code == 200, saved.text
    assert saved.json()["theme"] == "ocean" and saved.json()["layout"] == buttons
    seen = saved.json()["actions"]
    assert seen["p"]["available"] and seen["p"]["target"] == "Podwajanie"
    assert seen["p"]["details"]["values"] == [{"label": "Liczba", "value": 21}]
    assert seen["f"]["target"] == "Dom · light" and "n" not in seen

    # wybór w edytorze
    listed = await client.get("/api/x/pilot/processes?q=podw&limit=5", headers=ola)
    assert [p["id"] for p in listed.json()["items"]] == [process]
    tools = await client.get(f"/api/x/pilot/servers/{server}/tools?q=lig", headers=ola)
    assert [t["name"] for t in tools.json()["items"]] == ["light"]
    assert tools.json()["items"][0]["input_schema"]["required"] == ["room"]
    assert (
        await client.get(f"/api/x/pilot/servers/{server}/tools", headers=ula)
    ).status_code == 404

    async def press(element: str, head: dict[str, str], **extra: Any) -> Any:
        return await client.post(
            f"{one}/press", json={"element_id": element, **extra}, headers=head
        )

    for head in (ola, olek):
        if head is olek:
            share = f"/api/sharing/x.pilot.pilot/{pilot['id']}/users"
            ids = [who["olek"]["id"], who["ula"]["id"]]
            assert (await client.put(share, json={"user_ids": ids}, headers=ola)).status_code == 200
        ran = (await press("p", head, seen=seen["p"]["key"])).json()
        assert ran["ok"], ran
        await container.engine.wait(ran["run_id"])
        run = (await client.get(f"/api/process-runs/{ran['run_id']}", headers=head)).json()
        assert run["status"] == "succeeded" and run["steps"][0]["output"] == "Podwojone: 42.0"

    done = (await press("f", olek)).json()
    assert done["ok"] and done["arguments"] == {"room": "salon"}, done
    assert '"room": "salon"' in done["result"] and asked == []
    failed = (await press("b", ola)).json()
    assert not failed["ok"] and "Brak prądu" in failed["error"]

    # model i polecenie słowne
    assert (await client.get("/api/x/pilot/settings", headers=ola)).status_code == 403
    model = {"runtime": "claude-cli", "model": "haiku"}
    assert (await client.put("/api/x/pilot/settings", json=model, headers=szef)).json() == model
    spoken_run = (await press("s", ola)).json()
    assert spoken_run["ok"], spoken_run
    assert spoken_run["arguments"] == {"room": "kuchnia", "on": False}
    assert asked[0]["choice"] == ("claude-cli", "haiku")
    assert "Zgaś w kuchni" in asked[0]["prompt"] and '"room"' in asked[0]["prompt"]
    assert "salon" not in asked[0]["prompt"] and server not in asked[0]["prompt"]
    for text in (
        "Jasne, już gaszę.",
        '["kuchnia"]',
        '{"on": false}',
        '{"room": "a", "rm": 1}',
        "",
    ):
        reply["text"] = text
        wrong = (await press("s", ola)).json()
        assert not wrong["ok"] and "result" not in wrong and "arguments" not in wrong, text

    # klient nie podmieni akcji ani argumentów
    for extra in ({"action": broken}, {"arguments": {"room": "sejf"}}):
        assert (await press("f", ola, **extra)).status_code == 422
    assert (await press("n", ola)).status_code == 422
    assert (await press("zzz", ola)).status_code == 422
    changed = await press("f", ola, seen=seen["p"]["key"])
    assert changed.status_code == 409 and changed.json()["error"]["code"] == "pilot.changed"

    # widzi pilota, ale nie ma dostępu do tego, co uruchamia
    view = (await client.get(one, headers=ula)).json()
    assert view["editable"] is False
    assert all(e["action"] is None for e in view["layout"]["rows"][0]["columns"][0]["elements"])
    assert {k: v["available"] for k, v in view["actions"].items()} == dict.fromkeys("pfsb", False)
    assert view["actions"]["p"] == {"kind": "process", "available": False, "reason": "no_access"}
    for element in "pfsb":
        assert (await press(element, ula)).status_code == 403
    assert (await press("f", ula)).json()["error"]["code"] == "pilot.unavailable"
    assert (await client.get(one, headers=olek)).json()["actions"]["f"]["available"] is True
