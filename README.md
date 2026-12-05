# Evidence-grounded project memory

Course project (CSCI-GA 3033-091, Fall 2026). A memory for a software project's history (decisions, implementation
status, PR and issue state) built from GitHub events. Each record cites the events behind it. Updates go through
rules (later, higher-authority, model agreement) rather than through the LLM's label alone. We compare it with
no-memory, full-context, rolling-summary, RAG and append-only baselines on two repositories:
`litestar-org/litestar` (pilot) and `modelcontextprotocol/python-sdk` (evaluation).

- Design and plan: `PROJECT_GUIDE.md`.
- Method notes and decisions: `docs/method_notes.md`.
- Case studies: `docs/case_studies.md`.
- The evaluated system is frozen at git tag `eval-freeze`.

## Install

Python 3.12.

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -e ".[dev,figures]"
```

## Environment

Put keys in a git-ignored `.env` file in the project root. Never commit it.

- `ANTHROPIC_API_KEY`: every LLM call goes through `src/pmem/llm.py`. The system model is `claude-haiku-5-5`. Question
  drafting uses `claude-sonnet-5-5` (only `scripts/draft_questions.py`).
- `GITHUB_TOKEN`: only needed to fetch data.

Budget: `configs/default.yaml` (`llm.budget_usd`) is a hard cap on the running total of billed calls. Each script
also takes `--stop-at USD` to lower it for one run. Calls are cached on disk (`data/cache/llm.sqlite`); a repeated call
is free.

## Data

Raw data, event stores and caches are not in git. `configs/repos.yaml` pins each repository's HEAD sha, fetch range
and windows, so the same data can be fetched again:

```bash
PYTHONPATH=src .venv/bin/python scripts/fetch_repo.py modelcontextprotocol/python-sdk --since 2025-12-01T00:00:00Z
```

```bash
PYTHONPATH=src .venv/bin/python scripts/normalize_repo.py python-sdk
```

(Use `litestar-org/litestar --since 2025-11-11T00:00:00Z` / `litestar` for the pilot repository.) Readable dumps of
both windows are committed: `data/pilot/<repo>/events.md` and `reversal_clues.md`.

## Questions

All question files are in `data/questions/` (see its README).

- **Auto questions** (`*_auto.jsonl`): labelled from git, no LLM.
- **Hand-written questions**: written in `<repo>_manual.csv` and converted with `scripts/questions_from_csv.py <repo>`.
- **AI-drafted decision questions**: drafted from raw events only (`<repo>_candidates.csv`). They enter the test set
  only after a member marks `keep=Y`; then convert with `scripts/questions_from_csv.py <repo> --candidates`.

How to write and verify questions: `docs/ANNOTATION_HOWTO.md`.

## Reproduce

From the event stores and the LLM cache to every table and figure in `results/final/`:

```bash
bash scripts/reproduce.sh
```

With a full cache this makes no billed calls. The main steps, one by one:

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/final_eval.py --dry-run
```

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/final_eval.py --stop-at 30
```

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/final_report.py
```

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/h3_figure.py
```

What each step does:

1. `final_eval.py` runs configurations 0, 1, 2, 3, 3L, 4, 5 and 5R with 3 answer seeds on both repositories, into
   `results/final-<repo>-s<seed>/`.
2. `final_report.py` writes:
   - `main_table.csv`: accuracy with 95% CIs, accuracy on changed answers, stale-answer rate, by question group;
   - `paired.csv`: paired bootstrap;
   - `by_category.csv`;
   - `cost.csv`;
   - `ablations.csv`.
3. `h3_figure.py` draws accuracy vs. tokens.

Other experiments:

- Ablations on synthetic histories: `scripts/run_synth.py`, results in `results/ablations/`.
- Rule-gated vs. LLM-only updates on real data: `scripts/h2_real.py`, results in `results/h2_real/`.
- Error trace: `scripts/error_trace.py`.

## Demo (MCP server)

`src/pmem/mcp_server.py` is a read-only MCP server over the reconciled memory. Its five tools are
`get_project_state`, `get_history`, `who_changed`, `get_evidence` and `list_conflicts`. Setup, the Claude Code
connection command and demo scenarios: `docs/demo.md`.

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/build_memory.py --repo python-sdk --window eval --workers 6
```

```bash
HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src .venv/bin/python scripts/mcp_smoke.py
```

## Tests

```bash
.venv/bin/python -m pytest -q
```
