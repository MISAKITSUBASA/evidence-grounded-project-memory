# MCP demo: run sheet

A coding agent (Claude Code) answers questions about `modelcontextprotocol/python-sdk` using only the project memory.
The memory is served by `src/pmem/mcp_server.py`: read-only, stdio, 5 tools (`get_project_state`, `get_history`,
`who_changed`, `get_evidence`, `list_conflicts`). Every tool takes an optional `as_of` (a date such as `2026-02-01` or a
full ISO time); statuses and evidence ids are as of that time. The server makes no LLM calls.

Total stage time: about 6–8 minutes for the three scenarios, including talking.

## 1. Before the day (once per demo machine)

- [ ] Python env: `python3.12 -m venv .venv` and `.venv/bin/pip install -e ".[dev]"`.
- [ ] Event store `data/events/python-sdk.sqlite` (see README, Data).
- [ ] Memory store `data/memory/python-sdk.sqlite`. It replays config 5 from the LLM cache; essentially free when the
      cache is present:

  ```bash
  PYTHONPATH=scripts:src .venv/bin/python scripts/build_memory.py --repo python-sdk --window eval --workers 6
  ```

  The record ids below (r000050, r000055, r000060) are those of this frozen build (built at `eval-freeze`).
- [ ] Embedding model cached locally (run the smoke test once with the network on; after that it works offline).
- [ ] Smoke test, no agent (about 15 s; prints the 5 tools and each scenario's raw tool output):

  ```bash
  HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src .venv/bin/python scripts/mcp_smoke.py
  ```

- [ ] Server tests: `.venv/bin/python -m pytest -q tests/test_mcp_server.py`.
- [ ] Claude Code CLI installed and logged in (`claude auth login`, or `claude` then `/login`), on the account the demo
      will use. Check with `claude --version`.
- [ ] Record the backup video (section 6).

## 2. Start the demo (on stage)

From the project root, in a terminal with a large font:

```bash
bash demo/start.sh
```

This runs `claude --mcp-config demo/mcp.json --strict-mcp-config --tools "" --allowedTools "mcp__project-memory__*"`:

- `demo/mcp.json` is a project-local MCP config. It sets `PMEM_REPO=python-sdk` and `HF_HUB_OFFLINE=1` (no network
  needed). Nothing is added to your Claude Code config.
- `--strict-mcp-config` ignores your other MCP servers.
- `--tools ""` removes the file, shell and web tools, so the agent cannot read the repo's own data dumps. Every answer
  comes from the memory.
- `--allowedTools` lets the memory tools run without permission prompts.

Extra flags pass through (`bash demo/start.sh --model sonnet`). If `claude` is not on your PATH, set `CLAUDE_BIN`.

Optional check after it starts: type `/mcp`. It should show `project-memory` connected with 5 tools.

Alternative (persistent; changes your Claude Code config, so only if you want it): from the project root,

```bash
claude mcp add project-memory -e PMEM_REPO=python-sdk -e HF_HUB_OFFLINE=1 -- "$(pwd)/.venv/bin/python" -m pmem.mcp_server
```

Remove it afterwards with `claude mcp remove project-memory`. Without `--tools ""` the agent can also read files, so it
may open `data/pilot/python-sdk/events.md` instead of using the memory; `demo/start.sh` is the safer choice.

## 3. Scenarios: paste these prompts

Paste them in order into the same session. The prompts are pinned (`demo/prompts.json`): this exact wording made the
agent call the right tool with the right `as_of` in every test run. Timing is from the test runs (Claude Sonnet 5.5,
headless; section 7).

### Scenario 1: take over the project (about 30 s)

> You are new to modelcontextprotocol/python-sdk as of June 2026. Using the project-memory tools, what is the current
> state of the server API? Cite the event ids behind each point.

Expected tool calls: `get_project_state(topic="server API")`, usually followed by `list_conflicts()`.

Expected answer, three sections: current state, proposals (not current), flagged conflicts. Points to look for:

- The low-level `Server` takes `on_*` handler keyword arguments in its constructor instead of decorators (`pr:1985:merged`).
- Handlers get a `ServerRequestContext` and typed params (`commit:0a22a9dc33ee`, `pr:1985:merged`).
- `server.experimental.enable_tasks` was removed (`pr:2714:merged`).
- Proposed, not merged: the dispatcher rewrite (PR #2710) and a public handler API (PR #2146).

What to say: every point cites event ids, and open proposals and conflicts are listed apart from current state. The
agent did not read any code; this is all from the memory.

### Scenario 2: an answer that changed, then a rejected proposal (about 25 s + 20 s)

**2a.** Paste:

> As of 2026-02-01, what is the high-level server class called on main of modelcontextprotocol/python-sdk and how do I
> import it? Then open the change history of that record in the project memory (get_history, as of 2026-02-01) and show
> me what it was before, which record replaced which, and the evidence for the change.

Expected tool calls: `get_project_state(..., as_of="2026-02-01")`, then
`get_history("fastmcp.mcp_server_attribute", as_of="2026-02-01")`, often followed by `get_evidence` on
`commit:65c614e48e83` / `pr:1951:merged`.

Expected answer:

- `MCPServer`, `from mcp.server.mcpserver import MCPServer`; before: `FastMCP` from `mcp.server.fastmcp`.
- `r000055` "rename FastMCP class to MCPServer" (proposal, `pr:1951:opened`) was **superseded** by `r000060` (active,
  `commit:65c614e48e83`, `pr:1951:merged`) on 2026-01-25 13:45 UTC, reason `all_conditions_met` (later, merged, equal or
  higher authority, labels agreed).
- Often also: `r000110`, a proposed record from an issue #1970 comment, saying the rename is not on PyPI yet.

**2b.** Paste:

> Now as of 2026-02-11: was the proposal in PR #1946 to add a public mcp_server property to FastMCP adopted? Show that
> record's history in the project memory (get_history, as of 2026-02-11) and its status.

Expected tool calls: `get_history("fastmcp.mcp_server_attribute", as_of="2026-02-11")`.

Expected answer: No. `r000050` is a `rejected_proposal`: PR #1946 was closed without merging on 2026-02-10 16:02 UTC
(`pr:1946:closed`, `CLOSE_PROPOSED`). The agent usually also says the rename merge did not replace this proposal
because "a merge from a different PR may not replace another PR's open proposal" (rule F2).

What to say:

- The point is not that RAG gets this wrong: the RAG baseline answers both questions correctly too. The difference is
  what comes with the answer: an explicit change record (what was replaced, by what, when, and why) with evidence for
  each step, and a proposal kept apart from current state until its PR is merged or closed.
- Show the side-by-side (section 4).
- Story: before rule fixes F2/F3, `r000050` was wrongly marked "superseded" by the rename (case B in
  `docs/case_studies.md`). The audit trail exposed the error, and a general rule fixed it.

### Scenario 3: "why do you think so?" (about 15 s)

> Why do you think FastMCP was renamed to MCPServer in modelcontextprotocol/python-sdk? Show me the source event
> pr:1951:merged, tell me who last changed src/mcp/server/mcpserver/server.py as of 2026-02-01, and list the unresolved
> conflicts in the project memory as of 2026-02-13.

Expected tool calls: `get_evidence("pr:1951:merged")`,
`who_changed("src/mcp/server/mcpserver/server.py", as_of="2026-02-01")`, `list_conflicts(as_of="2026-02-13")`.

Expected answer:

- `pr:1951:merged`: "Rename `FastMCP` to `MCPServer`", merged by Kludex on 2026-01-25, with the GitHub URL. The PR body is
  empty, so a good answer says the reason is not stated and anything beyond the diff is inference.
- Last change to `server.py` as of 2026-02-01: Marcelo Trylesinski, `commit:14744c66c5f5`, 2026-01-27, PR #1957. This
  comes from git, never from the LLM.
- 8 unresolved conflicts as of 2026-02-13, each with its failed rule (mostly `lower_authority`). The agent usually points
  out `r000131`/`r000132`: issue #1975 says the README on main should not mention MCPServer, a lower-authority claim
  against the merged rename.

What to say: every claim can be traced to a raw event; attribution is deterministic; a contradiction that fails a rule
is flagged, not silently applied.

## 4. RAG side by side (scenario 2)

Precomputed, no LLM calls. Open in a second terminal or show the saved file:

```bash
HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src .venv/bin/python scripts/demo_rag_compare.py --case a2
```

```bash
HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src .venv/bin/python scripts/demo_rag_compare.py --case b2
```

Saved output: `results/demo/rag_vs_memory_a2.md` and `rag_vs_memory_b2.md`. Both show the RAG baseline's answer
(correct) with its retrieved chunks (a similarity-ordered list of events with no status and no link between them) next to
the memory's `get_history` table (status as of the date, which record replaced which, the decision and its reason).

## 5. If something goes off script

| What happens | What to do / say |
|---|---|
| The agent is slow (no output for over 30 s) | Normal answers take 15–30 s; the first `get_project_state` also loads the embedding model (a few seconds). Talk through the previous answer. After 60 s press Esc and paste the prompt again. |
| It calls a different tool first (e.g. `get_project_state` before `get_history`) | Fine: it usually then calls the right one. If it answers without `get_history`, follow up: "Open get_history for fastmcp.mcp_server_attribute as of 2026-02-01." |
| `get_history` returns `found: false` | It guessed an entity key. The result lists the closest keys; the agent normally retries. If not, give it the key `fastmcp.mcp_server_attribute`. |
| It uses a date without a time (`2026-02-01`) | Fine: the server reads a bare date as the start of that day, UTC. |
| It speculates about why (scenario 3) | Point out that it says so itself: the PR body is empty, so the evidence shows what changed, not why. |
| Wording differs from this sheet | Expected: wording and layout vary between runs; the facts, record ids and event ids did not in testing. |
| `/mcp` shows the server failed | Check you are in the project root and `data/memory/python-sdk.sqlite` exists; run the smoke test. If it still fails, switch to the backup video. |
| Network or login problems | Switch to the backup video (section 6). The server itself needs no network. |

## 6. Backup recording

Record all three scenarios once, end to end, with `bash demo/start.sh` (QuickTime: File > New Screen Recording, or OBS),
plus the side-by-side from section 4. Keep it on the demo machine and on a USB stick. If anything breaks for more than
about 30 s on stage, say "let me show the recorded run" and play it from the matching scenario.

Text transcripts of the test runs are in `results/demo/` (section 7) if a video is not possible.

## 7. Test runs

`scripts/demo_runs.py` runs the scenarios headless (`claude -p`, same flags as `demo/start.sh`) and saves stream-json
transcripts plus `results/demo/summary.md` (tool calls with arguments, time, fact checks, cited ids, full answers):

```bash
CLAUDE_BIN=$(which claude) PYTHONPATH=src .venv/bin/python scripts/demo_runs.py --model claude-sonnet-5-5 \
  --scenarios 1,2a_pinned,2b_pinned,3 --repeats 3
```

`--sequence` runs the scenarios as turns of one conversation, as on stage.

Results with Claude Sonnet 5.5 on the final server (2026-12-05):

| scenario | runs | pass | wall time (s) | tool calls |
|---|---|---|---|---|
| 1 take over | 3 | 3/3 | 28–29 | `get_project_state`, `list_conflicts` (all 3 identical) |
| 2a pinned | 3 | 3/3 | 25–27 | `get_project_state`, `get_history(fastmcp.mcp_server_attribute, 2026-02-01)`, 2–3 × `get_evidence` |
| 2b pinned | 3 | 3/3 | 21–23 | `get_project_state`, `get_history(fastmcp.mcp_server_attribute, 2026-02-11)` |
| 3 why | 3 | 3/3 | 13–14 | `get_evidence`, `who_changed`, `list_conflicts` (all 3 identical) |
| one conversation (1 → 2a → 2b → 3) | 2 | 8/8 turns | 27–29, 25–26, 10–13, 15–19 | as above; in 2b it goes straight to `get_history` (no `get_project_state`), 2a skips `get_evidence` |

These test runs used the project API key (Claude Code headless): $1.90 in all, dev runs included. They are not in
the evaluation's running total, which counts only `src/pmem/llm.py` calls.

Pass means every expected fact (regex) is in the answer and the expected tool was called with the right `as_of`.
Wording and layout vary between runs (tables in one, bullet lists in another); the facts, record ids and event ids were
the same in every run.

Development runs (`results/demo/dev-runs/`) showed why the prompts are pinned. With the unpinned wording of 2a ("What
was it before, and when did it change?") the answer was right 6/6 but the agent opened the change history in none of
them. It either guessed an entity key that does not exist (it copied the example key from the tool description) or
answered from `get_project_state` alone. The unpinned 2b skipped `get_history` in 1 of 3 runs. Server fixes made during
this testing (not part of the frozen evaluation system):

- `get_history` no longer lists decisions about other entities that were only compared with this entity's records (such
  `ADD_NEW unrelated` rows buried the one SUPERSEDE that matters).
- A missing entity key returns the closest existing keys by meaning, with a sample value, instead of by shared words.
- `as_of` accepts bare dates and any UTC offset.
- `get_history` and `list_conflicts` include a legend for the decision reasons (`all_conditions_met`,
  `other_pr_proposal`, `pr_closed`, `lower_authority`, ...).

## Known limits to mention if asked

- Record evidence has no timestamp of its own; the server filters evidence by event time for `as_of`.
- After rule fix F1, a PR's merge no longer "conflicts" with its own squash commit. python-sdk has 64 flags at the end of
  the window.
- Entity keys can be reused for different facts or split across several records for one fact (cases B and C). In the
  demo, the rename and PR #1946's property proposal share the key `fastmcp.mcp_server_attribute`.
- The agent's prose can add inference (e.g. why the rename happened); the tool output itself is only what the events say.
