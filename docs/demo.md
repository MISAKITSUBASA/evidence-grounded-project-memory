# MCP demo: project memory for a coding agent

The server is `src/pmem/mcp_server.py`. It is read-only, uses stdio, and has 5 tools: `get_project_state`,
`get_history`, `who_changed`, `get_evidence`, `list_conflicts`. Every tool takes an optional `as_of`; statuses and
evidence ids are as of that time.

## Setup (once)

Build the memory store. This replays config 5 from the LLM cache at essentially no cost (about $0.005 of cache misses
last time):

```bash
PYTHONPATH=scripts .venv/bin/python scripts/build_memory.py --repo python-sdk --window eval --workers 6
```

That writes `data/memory/python-sdk.sqlite` (git-ignored; rebuild it on another machine). The event store
`data/events/python-sdk.sqlite` must exist too.

Check the server without an agent:

```bash
HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk .venv/bin/python scripts/mcp_smoke.py
```

Connect it to Claude Code. `HF_HUB_OFFLINE=1` stops the embedding model from contacting the Hub on every start, so a
live demo doesn't depend on the network:

```bash
claude mcp add project-memory -e PMEM_REPO=python-sdk -e HF_HUB_OFFLINE=1 -- "$(pwd)/.venv/bin/python" -m pmem.mcp_server
```

Then `/mcp` in Claude Code should list `project-memory` with 5 tools. Any MCP client that can launch a stdio command
works the same way.

## Scenarios (1–2 minutes each)

Each scenario has a suggested prompt and the tool calls it should trigger.

1. **Take over the project.** "You are new to modelcontextprotocol/python-sdk as of June 2026. What is the current
   state of the server API?"
   - Calls `get_project_state("server API")`.
   - Point out that each record carries event ids, and that open proposals and conflicts are listed apart from
     current state.
2. **A question whose answer changed (FastMCP → MCPServer).** "As of 2026-02-01, what is the high-level server class
   called on main and how do I import it? What was it before?"
   - Calls `get_history("fastmcp.mcp_server_attribute", as_of="2026-02-01T00:00:00Z")`.
   - Shows `r000055` "rename FastMCP class to MCPServer" (proposed, `pr:1951:opened`) superseded on 2026-01-25 by
     `r000060` (active, `commit:65c614e48e83`, `pr:1951:merged`). Record ids are those of the frozen store built by
     `scripts/build_memory.py`.
   - The RAG baseline answers the same question correctly too (`results/python-sdk-cases-dev/3_rag.jsonl`, A2). The
     difference worth showing is the explicit change record with its superseding evidence, not the answer.
   - The same history, as of 2026-02-11, shows `r000050` (PR #1946's property proposal) as a `rejected_proposal`: "PR
     #1946 closed without merging at 2026-02-10".
   - Before the rule fixes F2/F3, this record was wrongly marked "superseded" by the rename (case B in
     `docs/case_studies.md`). That is a good story for "how the audit trail exposed an error, and the general rule that
     fixed it".
3. **"Why do you think so?"**
   - `get_evidence("pr:1951:merged")` returns the raw event and its GitHub URL.
   - `who_changed("src/mcp/server/mcpserver/server.py", as_of=…)` gives deterministic attribution from git.
   - `list_conflicts()` lists the flagged records.

Record a backup screen capture of all three scenarios (OBS or QuickTime).

## Known limits to mention if asked

- Record evidence has no timestamp of its own; the server filters evidence by event time for `as_of`.
- After rule fix F1, a PR's merge no longer "conflicts" with its own squash commit. python-sdk has 64 flags.
- Entity keys can be reused for different facts or split across several records for one fact (cases B and C).
