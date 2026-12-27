# SPDX-License-Identifier: Apache-2.0
"""Akcje przycisków: co przycisk uruchamia dla danej osoby i samo uruchomienie.

Zawsze z prawami osoby, która patrzy albo naciska. Proces i stałe argumenty narzędzia MCP idą bez modelu. „Polecenie
dla AI” to przebieg wybranego agenta z poleceniem autora przycisku.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from app.core.errors import DomainError
from app.core.redaction import redact

MAX_RESULT = 20_000

#: powody, przy których autor nie ma dostępu do akcji i nie może jej zapisać
DENIED = ("no_access", "no_permission", "no_tool")


def fingerprint(action: dict[str, Any]) -> str:
    text = json.dumps(action, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


class Actions:
    """Na czas jednego żądania: pamięta procesy i serwery, o które już pytał."""

    def __init__(self, host: Any, s: Any, actor: Any) -> None:
        self.host, self.s, self.actor = host, s, actor
        self._processes: dict[str, dict[str, Any] | None] = {}
        self._servers: dict[str, dict[str, Any] | None] = {}
        self._agents: dict[str, dict[str, Any] | None] = {}

    async def process(self, process_id: str) -> dict[str, Any] | None:
        if process_id not in self._processes:
            self._processes[process_id] = await self.host.process(
                self.s, self.actor, process_id
            )
        return self._processes[process_id]

    async def agent(self, agent_id: str) -> dict[str, Any] | None:
        if agent_id not in self._agents:
            self._agents[agent_id] = await self.host.agent(self.s, self.actor, agent_id)
        return self._agents[agent_id]

    async def server(self, server_id: str) -> dict[str, Any] | None:
        if server_id not in self._servers:
            self._servers[server_id] = await self.host.mcp_tools(
                self.s, self.actor, server_id
            )
        return self._servers[server_id]

    async def tool(self, server_id: str, name: str) -> dict[str, Any] | None:
        server = await self.server(server_id)
        return next(
            (t for t in (server or {}).get("tools", []) if t.get("name") == name), None
        )

    async def describe(self, action: dict[str, Any]) -> dict[str, Any]:
        """Bez dostępu nie zdradzamy nazw ani argumentów, tylko powód."""
        kind = action["type"]
        reason: str | None = None
        target = ""
        if kind == "process":
            process = await self.process(action["process_id"])
            if process is None:
                reason = "no_access"
            else:
                target = process["name"]
                if process.get("blocked"):
                    reason = process["blocked"]
                elif not process["startable"]:
                    reason = "not_ready"
        elif kind == "agent":
            agent = await self.agent(action["agent_id"])
            if agent is None:
                reason = "no_access"
            else:
                target = agent["name"]
                reason = agent.get("blocked")
        else:
            server = await self.server(action["server_id"])
            if server is None:
                reason = "no_access"
            else:
                target = f"{server['name']} · {action['tool']}"
                if await self.tool(action["server_id"], action["tool"]) is None:
                    reason = "no_tool"
        permission = "agent.run" if kind == "agent" else "process.run"
        if reason != "no_access" and not self.actor.can(permission):
            reason = "no_permission"
        out: dict[str, Any] = {
            "kind": kind,
            "available": reason is None,
            "reason": reason,
        }
        if reason in (None, "not_ready"):
            out["target"] = target
            out["details"] = await self._details(action)
            out["key"] = fingerprint(action)
        return out

    async def _details(self, action: dict[str, Any]) -> dict[str, Any]:
        kind = action["type"]
        if kind == "mcp":
            return {"arguments": redact(action["arguments"])}
        if kind == "agent":
            return {"prompt": action["prompt"]}
        process = await self.process(action["process_id"])
        fields = {f["key"]: f for f in (process or {}).get("inputs", [])}
        values = []
        for key, value in redact(action["values"]).items():
            if value in (None, "", [], {}):
                continue
            field = fields.get(key, {})
            names = {o["key"]: o["label"] for o in field.get("options") or []}
            if isinstance(value, str):
                value = names.get(value, value)
            elif isinstance(value, list):
                value = [names.get(v, v) if isinstance(v, str) else v for v in value]
            values.append({"label": field.get("label") or key, "value": value})
        return {"values": values, "input": action["input"]}

    async def run(self, action: dict[str, Any], label: str) -> dict[str, Any]:
        """Wywołujący sprawdził wcześniej dostęp (``describe``). Błąd wykonania wraca w wyniku, nie jako wyjątek."""
        info = await self.describe(action)
        out: dict[str, Any] = {"kind": action["type"], "target": info.get("target", "")}
        try:
            if action["type"] == "process":
                out["details"] = info["details"]
                out["run_id"] = await self.host.start_process(
                    self.s,
                    self.actor,
                    action["process_id"],
                    values=action["values"],
                    input_text=action["input"],
                    label=label,
                )
            elif action["type"] == "agent":
                out["details"] = info["details"]
                out["agent_run_id"] = await self.host.run_agent(
                    self.s, self.actor, action["agent_id"], action["prompt"]
                )
            else:
                arguments = action["arguments"]
                out["arguments"] = redact(arguments)
                result = await self.host.call_mcp_tool(
                    self.s, self.actor, action["server_id"], action["tool"], arguments
                )
                out["result"] = result[:MAX_RESULT]
        except DomainError as exc:
            await self.s.rollback()
            issues = [str(getattr(i, "message", "")) for i in exc.issues]
            out["error"] = " ".join(dict.fromkeys([exc.message, *filter(None, issues)]))
        out["ok"] = "error" not in out
        return out
