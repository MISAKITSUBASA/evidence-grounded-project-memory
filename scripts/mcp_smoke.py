#!/usr/bin/env python
"""Connect to the MCP server over stdio like a client would, list the tools, and run the three demo scenarios.

    PMEM_REPO=python-sdk HF_HUB_OFFLINE=1 python scripts/mcp_smoke.py
"""
import asyncio
import json
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CALLS = [
    # scenario 1: take over the project, "what is the state?"
    ("get_project_state", {"topic": "server API and module layout"}),
    # scenario 2: a question whose answer changed (FastMCP -> MCPServer), as of a date after the change
    ("get_history", {"entity": "fastmcp.mcp_server_attribute", "as_of": "2026-02-01T00:00:00Z"}),
    # scenario 3: "why do you think so?" -> evidence
    ("get_evidence", {"event_id": "pr:1951:merged"}),
    ("who_changed", {"path_or_entity": "src/mcp/server/mcpserver/server.py", "as_of": "2026-02-01T00:00:00Z"}),
    ("list_conflicts", {"as_of": "2026-02-13T00:00:00Z"}),
]


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=["-m", "pmem.mcp_server"],
                                   env={**os.environ, "PMEM_REPO": os.environ.get("PMEM_REPO", "python-sdk")})
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", sorted(t.name for t in tools.tools))
            for name, args in CALLS:
                res = await s.call_tool(name, args)
                text = "".join(getattr(c, "text", "") for c in res.content)
                print(f"\n== {name}({args}) -> {len(text)} chars")
                print(json.dumps(json.loads(text), indent=1)[:700])
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
