# SPDX-License-Identifier: Apache-2.0
"""Od początku do końca w XBPM: instalacja paczki, uprawnienia, unikalność i udostępnianie.

Uruchomienie z katalogu ``backend`` XBPM, po ``npm run pack`` tutaj:
``.venv/Scripts/python -m pytest ../../xbpm-pilot/tests/test_in_xbpm.py -c pyproject.toml --rootdir=. -p tests.fixtures --timeout=120``
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from sqlalchemy import select

pytest.importorskip("modules.addons", reason="test działa tylko w środowisku XBPM")

from modules import agents, audit, chat, identity, mcp_gateway, runtime
from modules.identity import sessions
from modules.runtime.cli import ClaudeCliRuntime

PACKAGE = Path(__file__).resolve().parents[1] / "dist" / "xbpm-pilot.zip"
FAKE_MCP = Path(__file__).with_name("fake_mcp.py")
FAKE_CLI = Path(runtime.__file__).parent / "tests" / "fake_claude.py"
SCOPES = (
    "services",
    "mcp",
    "skills",
    "knowledge",
    "agents",
    "processes",
    "triggers",
    "objects",
    "pages",
)
PASSWORD = "Atrapa-Testowa#3x9-test"  # noqa: S105
ACCOUNTS = {
    "szef": ["administrator"],
    "ola": ["process_author"],
    "olek": ["executor"],
    "ula": ["process_author"],
}


def button(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "type": kind, "action": None, **extra}


def layout(*elements: dict[str, Any]) -> dict[str, Any]:
    return {
        "rows": [{"id": "r1", "columns": [{"id": "c1", "elements": list(elements)}]}]
    }


async def people(client: Any, container: Any) -> dict[str, dict[str, Any]]:
    async with container.db.sessionmaker() as s:
        for username, roles in ACCOUNTS.items():
            user = await identity.service.create_user(
                s, username, username.title(), roles
            )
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


async def test_whole_flow(
    client: Any, container: Any, settings: Any, tmp_path: Path
) -> None:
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
        "permission": "remote.view",
    }
    listed = (await client.get("/api/addons", headers=ola)).json()["installed"]
    assert [a["id"] for a in listed] == ["pilot"]
    script = await client.get("/api/addons/pilot/web/index.js", headers=ola)
    assert script.status_code == 200

    base = "/api/x/pilot/pilots"
    assert (await client.get(base)).status_code == 401
    assert (
        await client.post(base, json={"name": "  "}, headers=ola)
    ).status_code == 422
    created = await client.post(base, json={"name": "Salon"}, headers=ola)
    assert created.status_code == 201, created.text
    one = f"{base}/{created.json()['id']}"
    assert (
        created.json()["layout"] == {"rows": []} and created.json()["editable"] is True
    )

    good = layout(
        button("a", "arrow", value="up"),
        button("b", "letter", value="K"),
        button("c", "esc"),
    )
    saved = await client.put(one, json={"name": "Salon", "layout": good}, headers=ola)
    assert saved.status_code == 200, saved.text
    assert saved.json()["buttons"] == 3 and saved.json()["layout"] == good
    for twice in (
        layout(button("a", "arrow", value="up"), button("b", "arrow", value="up")),
        layout(button("a", "letter", value="K"), button("b", "letter", value="K")),
    ):
        refused = await client.put(
            one, json={"name": "Salon", "layout": twice}, headers=ola
        )
        assert refused.status_code == 422 and "już na pilocie" in refused.text
    assert (await client.get(one, headers=ola)).json()["layout"] == good

    # prywatny pilot: inni go nie widzą, administrator widzi i może zmienić
    assert (await client.get(base, headers=olek)).json()["items"] == []
    assert (await client.get(one, headers=olek)).status_code == 404
    assert (await client.delete(one, headers=olek)).status_code == 403
    assert (await client.get(one, headers=szef)).json()["editable"] is True

    # udostępnienie osobie i grupie oknem platformy
    share = f"/api/sharing/x.pilot.pilot/{created.json()['id']}"
    assert (await client.get(share, headers=olek)).status_code == 404
    done = await client.put(
        f"{share}/users", json={"user_ids": [who["olek"]["id"]]}, headers=ola
    )
    assert done.status_code == 200, done.text
    group = await client.post(
        "/api/groups",
        json={"name": "Dyżur", "user_ids": [who["ula"]["id"]]},
        headers=szef,
    )
    assert group.status_code == 201, group.text
    group_id = group.json()["id"]
    done = await client.put(
        f"{share}/groups", json={"group_ids": [group_id]}, headers=ola
    )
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
    public = await client.put(
        f"{share}/visibility", json={"visibility": "public"}, headers=ola
    )
    assert public.status_code == 200, public.text
    assert [
        p["name"] for p in (await client.get(base, headers=olek)).json()["items"]
    ] == ["Salon"]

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
    "inputs": {
        "sections": [
            {"fields": [{"key": "liczba", "label": "Liczba", "type": "number"}]}
        ]
    },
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
    made = await client.post(
        "/api/processes", json={"name": "Podwajanie"}, headers=head
    )
    assert made.status_code == 201, made.text
    process = made.json()["id"]
    saved = await client.put(f"/api/processes/{process}", json=PROCESS, headers=head)
    assert saved.status_code == 200 and saved.json()["ready"], saved.text
    published = await client.post(
        f"/api/processes/{process}/publish", json={}, headers=head
    )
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
    client: Any, container: Any, settings: Any, tmp_path: Path
) -> None:
    settings.data_dir = str(tmp_path / "var")
    container.runs.runtime = ClaudeCliRuntime([sys.executable, str(FAKE_CLI)])
    who = await people(client, container)
    szef, ola, olek, ula = (who[n]["headers"] for n in ACCOUNTS)
    package = PACKAGE.read_bytes()
    assert (
        await client.post("/api/addons/upload", content=package, headers=szef)
    ).status_code == 200
    process, server = await resources(client, szef)
    made = await client.post("/api/agents", json={"name": "Gaszący"}, headers=szef)
    assert made.status_code == 201, made.text
    helper = made.json()["id"]

    base = "/api/x/pilot/pilots"
    pilot = (await client.post(base, json={"name": "Dom"}, headers=ola)).json()
    one = f"{base}/{pilot['id']}"
    in_process = {
        "type": "process",
        "process_id": process,
        "values": {"liczba": 21},
        "input": "",
    }
    fixed = {
        "type": "mcp",
        "server_id": server,
        "tool": "light",
        "arguments": {"room": "salon"},
    }
    spoken = {"type": "agent", "agent_id": helper, "prompt": "Zgaś w kuchni"}
    broken = {"type": "mcp", "server_id": server, "tool": "broken", "arguments": {}}
    buttons = layout(
        button("p", "digit", value="1", action=in_process),
        button("f", "digit", value="2", action=fixed),
        button("s", "digit", value="3", action=spoken),
        button("b", "digit", value="4", action=broken),
        button("n", "digit", value="5"),
    )
    body = {"name": "Dom", "layout": buttons}

    # autor bez dostępu nie zapisze akcji
    refused = await client.put(one, json=body, headers=ola)
    assert (
        refused.status_code == 403
        and refused.json()["error"]["code"] == "pilot.action_denied"
    )
    for kind, item in (("process", process), ("mcp", server), ("agent", helper)):
        shared = await client.put(
            f"/api/sharing/{kind}/{item}/users",
            json={"user_ids": [who["ola"]["id"], who["olek"]["id"]]},
            headers=szef,
        )
        assert shared.status_code == 200, shared.text
    missing = {**fixed, "tool": "nope"}
    bad = layout(button("f", "digit", value="2", action=missing))
    assert (
        await client.put(one, json={**body, "layout": bad}, headers=ola)
    ).status_code == 403
    saved = await client.put(one, json=body, headers=ola)
    assert saved.status_code == 200, saved.text
    assert saved.json()["layout"] == buttons
    seen = saved.json()["actions"]
    assert seen["p"]["available"] and seen["p"]["target"] == "Podwajanie"
    assert seen["p"]["details"]["values"] == [{"label": "Liczba", "value": 21}]
    assert seen["f"]["target"] == "Dom · light" and "n" not in seen
    assert seen["s"]["target"] == "Gaszący"
    assert seen["s"]["details"] == {"prompt": "Zgaś w kuchni"}
    picker = await client.get("/api/x/pilot/agents?q=gasz", headers=ola)
    assert [a["id"] for a in picker.json()["items"]] == [helper]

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
            assert (
                await client.put(share, json={"user_ids": ids}, headers=ola)
            ).status_code == 200
        ran = (await press("p", head, seen=seen["p"]["key"])).json()
        assert ran["ok"], ran
        await container.engine.wait(ran["run_id"])
        run = (
            await client.get(f"/api/process-runs/{ran['run_id']}", headers=head)
        ).json()
        assert (
            run["status"] == "succeeded"
            and run["steps"][0]["output"] == "Podwojone: 42.0"
        )

    done = (await press("f", olek)).json()
    assert done["ok"] and done["arguments"] == {"room": "salon"}, done
    assert '"room": "salon"' in done["result"]
    failed = (await press("b", ola)).json()
    assert not failed["ok"] and "Brak prądu" in failed["error"]

    # polecenie dla AI: przebieg wybranego agenta jako naciskający
    spoken_run = (await press("s", ola)).json()
    assert spoken_run["ok"] and spoken_run["agent_run_id"], spoken_run
    path = f"/api/runs/{spoken_run['agent_run_id']}"
    assert (await client.get(f"{path}/delegation", headers=ola)).status_code == 200
    assert (await client.get(f"{path}/delegation", headers=ula)).status_code == 404
    await container.runs.wait(spoken_run["agent_run_id"])
    async with container.db.sessionmaker() as s:
        row = await s.get(runtime.AgentRun, spoken_run["agent_run_id"])
        assert row.owner_id == who["ola"]["id"] and "Zgaś w kuchni" in row.prompt

    # klient nie podmieni akcji ani argumentów
    for extra in ({"action": broken}, {"arguments": {"room": "sejf"}}):
        assert (await press("f", ola, **extra)).status_code == 422
    assert (await press("n", ola)).status_code == 422
    assert (await press("zzz", ola)).status_code == 422
    changed = await press("f", ola, seen=seen["p"]["key"])
    assert (
        changed.status_code == 409
        and changed.json()["error"]["code"] == "pilot.changed"
    )

    # widzi pilota, ale nie ma dostępu do tego, co uruchamia
    view = (await client.get(one, headers=ula)).json()
    assert view["editable"] is False
    assert all(
        e["action"] is None for e in view["layout"]["rows"][0]["columns"][0]["elements"]
    )
    assert {k: v["available"] for k, v in view["actions"].items()} == dict.fromkeys(
        "pfsb", False
    )
    assert view["actions"]["p"] == {
        "kind": "process",
        "available": False,
        "reason": "no_access",
    }
    for element in "pfsb":
        assert (await press(element, ula)).status_code == 403
    assert (await press("f", ula)).json()["error"]["code"] == "pilot.unavailable"
    assert (await client.get(one, headers=olek)).json()["actions"]["f"][
        "available"
    ] is True


async def agent(
    client: Any, container: Any, user_id: str, taint: str = "own_data"
) -> dict[str, str]:
    """Przebieg agenta w rozmowie przewodnika, uruchomiony przez tę osobę: nagłówki z przepustką."""
    spec = agents.ResolvedAgentSpec(name="Przewodnik", builder=sorted(SCOPES))
    builtins = [
        n for provide in container.runs.builtin_providers for n in provide(spec)
    ]
    async with container.db.sessionmaker() as s:
        principal = await identity.principal_for(s, await s.get(identity.User, user_id))
        made = await agents.create_agent(
            s,
            principal,
            spec.model_copy(update={"name": f"A{uuid4().hex[:8]}", "builder": []}),
        )
        conv = chat.Conversation(agent_id=made.id, title="R", owner_id=user_id)
        s.add(conv)
        await s.flush()
        run = runtime.AgentRun(
            agent_id=made.id,
            agent_version=made.version,
            conversation_id=conv.id,
            owner_id=user_id,
            prompt="x",
            workdir="w",
            session_id=conv.id,
            taint=taint,
        )
        s.add(run)
        await s.flush()
        token = await mcp_gateway.issue(
            s,
            tools=[],
            builtins=builtins,
            run_id=run.id,
            agent_id=made.id,
            user_id=user_id,
        )
        await s.commit()
    return {"Authorization": f"Bearer {token}"}


async def use(client: Any, head: dict[str, str], tool: str, **arguments: Any) -> Any:
    """Wynik narzędzia (obiekt) albo tekst odmowy."""
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": f"builder_pilot_{tool}", "arguments": arguments},
    }
    reply = (await client.post("/api/mcp", json=body, headers=head)).json()
    result = reply.get("result")
    if result is None:
        return reply["error"]["message"]
    text = result["content"][0]["text"]
    return text if result["isError"] else json.loads(text)


async def test_agent_manages_pilots(
    client: Any, container: Any, settings: Any, tmp_path: Path
) -> None:
    settings.data_dir = str(tmp_path / "var")
    who = await people(client, container)
    szef, ola, _olek, _ula = (who[n]["headers"] for n in ACCOUNTS)
    package = PACKAGE.read_bytes()
    assert (
        await client.post("/api/addons/upload", content=package, headers=szef)
    ).status_code == 200
    process, server = await resources(client, szef)
    in_process = {
        "type": "process",
        "process_id": process,
        "values": {"liczba": 2},
        "input": "",
    }
    fixed = {
        "type": "mcp",
        "server_id": server,
        "tool": "light",
        "arguments": {"room": "salon"},
    }

    head = await agent(client, container, who["ola"]["id"])
    assert "process_id" in json.dumps(await use(client, head, "get_schema"))
    # bez dostępu do celu agent go nie zapisze i nie zostaje po nim pusty pilot
    refused = await use(
        client,
        head,
        "create",
        name="Dom",
        layout=layout(button("a", "esc", action=in_process)),
    )
    assert "Nie masz dostępu" in refused
    assert (await use(client, head, "list"))["total"] == 0
    assert (await use(client, head, "targets", kind="process"))["total"] == 0
    for kind, item in (("process", process), ("mcp", server)):
        path = f"/api/sharing/{kind}/{item}/users"
        await client.put(path, json={"user_ids": [who["ola"]["id"]]}, headers=szef)

    head = await agent(client, container, who["ola"]["id"])
    assert [
        p["id"] for p in (await use(client, head, "targets", kind="process"))["items"]
    ] == [process]
    inputs = await use(client, head, "targets", kind="process", id=process)
    assert [f["key"] for f in inputs["inputs"]] == ["liczba"]
    tools = await use(client, head, "targets", kind="tool", id=server, q="light")
    assert tools["items"][0]["input_schema"]["required"] == ["room"]

    buttons = layout(
        button("a", "esc", action=in_process),
        button("b", "tab", action=fixed),
        button("c", "space"),
    )
    made = await use(client, head, "create", name="Dom", layout=buttons)
    assert made["buttons"] == 3, made
    one = f"/api/x/pilot/pilots/{made['id']}"
    stored = (await client.get(one, headers=ola)).json()
    assert stored["layout"] == buttons and stored["editable"]
    mine = await use(client, head, "get", id=made["id"])
    assert mine["actions"]["a"]["target"] == "Podwajanie" and mine["layout"] == buttons
    assert "Nieznane narzędzie" in await use(client, head, "press", id=made["id"])

    # element bez pola action zachowuje akcję
    bare = copy.deepcopy(buttons)
    for element in bare["rows"][0]["columns"][0]["elements"]:
        del element["action"]
    assert (await use(client, head, "save", id=made["id"], layout=bare))["buttons"] == 3
    assert (await client.get(one, headers=ola)).json()["layout"] == buttons

    # inny użytkownik: prywatnego nie widzi, udostępnionego nie zmienia i nie widzi akcji z układu
    other = await agent(client, container, who["olek"]["id"])
    assert (await use(client, other, "list"))["total"] == 0
    assert "Nie znaleziono" in await use(client, other, "get", id=made["id"])
    share = f"/api/sharing/x.pilot.pilot/{made['id']}/users"
    await client.put(share, json={"user_ids": [who["olek"]["id"]]}, headers=ola)
    other = await agent(client, container, who["olek"]["id"])
    seen = await use(client, other, "get", id=made["id"])
    assert all(
        e["action"] is None for e in seen["layout"]["rows"][0]["columns"][0]["elements"]
    )
    assert seen["actions"]["a"] == {
        "kind": "process",
        "available": False,
        "reason": "no_access",
    }
    for tool in ("save", "delete"):
        assert "nie powstał w tej rozmowie" in await use(
            client, other, tool, id=made["id"]
        )

    # przebieg z obcymi danymi nie ustawia i nie zmienia przycisków z akcją
    foreign = await agent(client, container, who["ola"]["id"], taint="foreign")
    new = await use(
        client,
        foreign,
        "create",
        name="Obcy",
        layout=layout(button("a", "esc", action=fixed)),
    )
    assert "spoza firmy" in new, new
    plain = await use(
        client, foreign, "create", name="Pusty", layout=layout(button("z", "space"))
    )
    assert plain["buttons"] == 1, plain
    changed = {**fixed, "arguments": {"room": "sejf"}}
    for bad in (
        layout(button("a", "esc", action=changed)),
        layout(button("x", "esc", action=fixed)),
        layout(button("c", "space", action=None)),
    ):
        # pilot utworzony przez ten sam przebieg, z akcją dopisaną przez człowieka
        await client.put(
            f"/api/x/pilot/pilots/{plain['id']}",
            json={"name": "Pusty", "layout": layout(button("a", "esc", action=fixed))},
            headers=ola,
        )
        answer = await use(client, foreign, "save", id=plain["id"], layout=bad)
        assert "spoza firmy" in answer, answer
    renamed = await use(client, foreign, "save", id=plain["id"], name="Inna nazwa")
    assert renamed["name"] == "Inna nazwa", renamed
    kept = (await client.get(f"/api/x/pilot/pilots/{plain['id']}", headers=ola)).json()
    assert kept["layout"] == layout(button("a", "esc", action=fixed))

    # usuwa tylko to, co powstało w tej rozmowie, a wszystko zostaje w audycie
    assert (await use(client, foreign, "delete", id=plain["id"]))["deleted"] is True
    async with container.db.sessionmaker() as s:
        actions = set(
            await s.scalars(
                select(audit.AuditLog.action).where(
                    audit.AuditLog.target_type == "addon:pilot"
                )
            )
        )
    assert actions == {
        "builder.pilot.create",
        "builder.pilot.update",
        "builder.pilot.delete",
    }


async def test_roles_decide_who_views_and_who_creates(
    client: Any, container: Any, settings: Any, tmp_path: Path
) -> None:
    settings.data_dir = str(tmp_path / "var")
    who = await people(client, container)
    szef, ola, olek, _ula = (who[n]["headers"] for n in ACCOUNTS)
    package = PACKAGE.read_bytes()
    assert (
        await client.post("/api/addons/upload", content=package, headers=szef)
    ).status_code == 200
    base = "/api/x/pilot/pilots"
    pilot = (await client.post(base, json={"name": "Dom"}, headers=ola)).json()
    share = f"/api/sharing/x.pilot.pilot/{pilot['id']}/users"
    await client.put(share, json={"user_ids": [who["olek"]["id"]]}, headers=ola)

    # wykonawca widzi udostępnionego pilota, ale niczego nie tworzy ani nie zmienia
    assert [
        p["id"] for p in (await client.get(base, headers=olek)).json()["items"]
    ] == [pilot["id"]]
    assert (
        await client.post(base, json={"name": "Mój"}, headers=olek)
    ).status_code == 403
    assert (await client.get("/api/x/pilot/agents", headers=olek)).status_code == 403
    assert (
        await client.delete(f"{base}/{pilot['id']}", headers=olek)
    ).status_code == 403
    head = await agent(client, container, who["olek"]["id"])
    assert (await use(client, head, "list"))["total"] == 1
    assert "uprawnie" in (await use(client, head, "create", name="Mój")).lower()

    # bez uprawnienia do podglądu konto nie ma dostępu wcale
    async with container.db.sessionmaker() as s:
        user = await s.get(identity.User, who["olek"]["id"])
        user.custom_permissions = True
        await s.commit()
    assert (await client.get(base, headers=olek)).status_code == 403


async def test_app_client(
    client: Any, container: Any, settings: Any, tmp_path: Path
) -> None:
    """Aplikacja (Desktop, PWA, telefon): token z ``pilots.use``, lista, układ, naciśnięcie i przebieg."""
    helpers = pytest.importorskip("modules.external_api.tests.helpers")
    settings.data_dir = str(tmp_path / "var")
    container.runs.runtime = ClaudeCliRuntime([sys.executable, str(FAKE_CLI)])
    assert (
        await client.post("/api/addons/upload", content=PACKAGE.read_bytes())
    ).status_code == 200
    shown = await helpers.process(client, "Widoczny", [{"kind": "desktop"}])
    hidden = await helpers.process(client, "Ukryty", [])
    base = "/api/x/pilot/pilots"
    pid = (await client.post(base, json={"name": "Salon"})).json()["id"]
    act = lambda p: {
        "type": "process",
        "process_id": p,
        "values": {"tekst": "x"},
        "input": "",
    }  # noqa: E731
    remote = layout(
        button("a", "arrow", value="up", action=None),
        button("b", "letter", value="K"),
        button("c", "enter"),
    )
    elements = remote["rows"][0]["columns"][0]["elements"]
    elements[1]["action"], elements[2]["action"] = act(shown), act(hidden)
    saved = await client.put(f"{base}/{pid}", json={"name": "Salon", "layout": remote})
    assert saved.status_code == 200, saved.text

    await helpers.enable(client)
    scope = "processes.read runs.start runs.read pilots.use"
    head = helpers.bearer(await helpers.login(client, scope=scope))
    api = "/api/ext/v1/addons/pilot"
    assert (await client.get("/api/ext/v1/me", headers=head)).json()["features"][
        "pilot"
    ] is True
    listed = (await client.get(f"{api}/pilots?q=sal", headers=head)).json()
    assert listed["total"] == 1 and listed["items"][0]["buttons"] == 3
    one = (await client.get(f"{api}/pilots/{pid}", headers=head)).json()
    a, b, c = one["rows"][0]["columns"][0]["elements"]
    assert a["action"] is None and b["action"]["available"] is True
    assert c["action"] == {
        "kind": "process",
        "available": False,
        "reason": "not_in_app",
    }
    assert "process_id" not in json.dumps(one)

    press = f"{api}/pilots/{pid}/press"
    extra = {"element_id": "b", "seen": b["action"]["key"], "action": act(hidden)}
    assert (await client.post(press, json=extra, headers=head)).status_code == 422
    assert (
        await client.post(press, json={"element_id": "b"}, headers=head)
    ).status_code == 422
    stale = {"element_id": "b", "seen": "stary"}
    assert (await client.post(press, json=stale, headers=head)).status_code == 409
    refused = await client.post(
        press, json={"element_id": "c", "seen": "x"}, headers=head
    )
    assert refused.status_code == 403
    done = await client.post(
        press, json={"element_id": "b", "seen": b["action"]["key"]}, headers=head
    )
    assert done.status_code == 200 and done.json()["ok"], done.text
    run_id = done.json()["run_id"]
    seen = await client.get(f"{api}/activity/process/{run_id}", headers=head)
    assert seen.status_code == 200 and seen.json()["id"] == run_id
    assert (
        await client.get(f"{api}/activity/agent/{run_id}", headers=head)
    ).status_code == 404
