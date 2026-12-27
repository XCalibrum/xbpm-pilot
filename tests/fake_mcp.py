# SPDX-License-Identifier: Apache-2.0
"""Udawany serwer MCP (stdio) do testów i prób: narzędzia ``light`` i ``broken``, bez zależności."""

from __future__ import annotations

import json
import sys
import time

TOOLS = [
    {
        "name": "light",
        "description": "Włącza albo wyłącza światło w pokoju.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "room": {
                    "type": "string",
                    "title": "Pokój",
                    "description": "Nazwa pokoju",
                },
                "on": {"type": "boolean", "title": "Włączone"},
                "level": {"type": "integer", "title": "Jasność"},
                "mode": {"type": "string", "title": "Tryb", "enum": ["dzień", "noc"]},
                "tags": {
                    "type": "array",
                    "title": "Etykiety",
                    "items": {"type": "string"},
                },
            },
            "required": ["room"],
        },
    },
    {
        "name": "broken",
        "description": "Zawsze kończy się błędem.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def answer(method: str, params: dict) -> dict:
    if method == "initialize":
        return {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "serverInfo": {"name": "fake"},
        }
    if method == "tools/list":
        return {"tools": TOOLS}
    if method == "tools/call":
        if params.get("name") == "broken":
            return {
                "content": [{"type": "text", "text": "Brak prądu."}],
                "isError": True,
            }
        time.sleep(float(sys.argv[1]) if len(sys.argv) > 1 else 0)  # próby: widać „w toku”
        text = json.dumps(params.get("arguments"), ensure_ascii=False, sort_keys=True)
        return {"content": [{"type": "text", "text": f"Światło ustawione: {text}"}]}
    return {}


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for line in sys.stdin:
        message = json.loads(line)
        if "id" not in message:
            continue
        result = answer(message["method"], message.get("params") or {})
        print(
            json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}),
            flush=True,
        )


if __name__ == "__main__":
    main()
