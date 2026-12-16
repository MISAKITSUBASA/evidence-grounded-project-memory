# Evidence-grounded project memory

Course project (CSCI-GA 3033-091, Fall 2026). A memory for a software project's history (decisions, implementation
status, PR and issue state) built from GitHub events. Each record cites the events behind it. Updates go through
rules (later, higher-authority, model agreement, merged) rather than through the LLM's label alone, and attribution is
read from git metadata, never from the model. We compare it with no-memory, full-context, rolling-summary, RAG and
append-only baselines on two repositories: `litestar-org/litestar` (pilot) and `modelcontextprotocol/python-sdk`
(evaluation). A read-only MCP server lets a coding agent query the memory.

- Final report: `report/report.pdf` (LaTeX source `report/main.tex`).
- Design and plan: `PROJECT_GUIDE.md`.
- Method notes and decisions: `docs/method_notes.md`.
- Case studies: `docs/case_studies.md`.
- Demo run sheet: `docs/demo.md`.
- The evaluated system is frozen at git tag `eval-freeze`.

## Results at a glance

229 questions over both repositories, 3 answer seeds, one model (`claude-haiku-5-5`) and the same answer prompt for
every configuration. Stale: share of stale answers on the 131 questions whose answer changed during the window.

| config | what it is | accuracy | 95% CI | stale |
|---|---|---|---|---|
| 0 | no memory | 0.0% | 0–0 | 0.0% |
| 1 | full history in context (80k-token cap) | 32.0% | 26.2–38.0 | 0.0% |
| 2 | rolling summary | 21.2% | 16.3–26.5 | 0.0% |
| 3 | RAG over raw events | 80.6% | 75.4–85.3 | 4.3% |
| 3L | RAG + deterministic git lookup | 89.2% | 85.2–93.0 | 2.0% |
| 4 | append-only memory (no reconciliation) | 49.2% | 42.9–55.6 | 5.1% |
| **5** | **reconciled memory + lookup (ours)** | 84.7% | 80.1–88.9 | **0.5%** |
| **5R** | **records + RAG chunks + lookup (ours)** | **90.5%** | 86.8–94.0 | 1.0% |

- Config 5 has the lowest observed stale rate among configs 3, 3L, 4, 5 and 5R (its difference from 3L is not
  significant), but is 4.5 points below 3L in accuracy (paired bootstrap, p = 0.04, uncorrected). 5R has the highest
  observed accuracy; its difference from 3L is not significant (p = 0.42).
- The 157 auto questions were also used during development (a regression set). On the 72 non-template questions:
  5R 85.2%, 3L 76.9%, 5 73.1%.
- Rule-gated updates make far fewer wrong overwrites than letting the LLM decide: 17.5% vs. 85.3% on 6 synthetic
  projects with exact labels, and an estimated 52% vs. 86% on real python-sdk decisions (counterfactual at the rule
  system's decision points, blinded human check of 70 sampled decisions).
- Per question, config 5 uses about 2.5k tokens (full history: 58–66k). Keeping the memory up to date costs about 13k
  tokens per event.
- Human scores of 200 answers (non-template questions, seed 0) agree with the automatic judge on 97.5% (Cohen's
  κ = 0.95).

All tables: `results/final/` (main table, paired tests, categories, cost, ablations), `results/ablations/`,
`results/h2_real/`, `results/human_scoring/`.

## Repository layout

```
src/pmem/            shared logic
  events/            GitHub and git fetch, normalisation, SQLite event store
  memory/            extraction, verification, candidates, relation labels, update rules, lookup, records store, 5R
  baselines/         configurations 0-4 and 3L
  qa/                questions, answer prompt, judge, citation post-check, auto labels
  eval/              runner and metrics
  synth/             synthetic histories with exact labels and their scoring
  llm.py             the one LLM client: disk cache, budget cap, usage log
  mcp_server.py      read-only MCP server (the demo)
scripts/             experiments and analysis (one script per step, see below)
configs/             default.yaml (model, budgets, caps), repos.yaml (pinned repositories and windows)
prompts/             prompts for drafting candidate questions
data/                questions, check sheets, synthetic projects (see data/README.md)
results/             one directory per run, plus results/final/ for the report tables
demo/                demo launcher, MCP config, pinned demo prompts
docs/                method notes, case studies, demo run sheet, annotation guide
report/              final report (PDF, LaTeX source, figures)
tests/               unit and integration tests, MCP server tests
```

## Requirements and cost

- Python 3.12, macOS or Linux. No GPU: the embedding model (`BAAI/bge-small-en-v1.5`) runs on CPU.
- Disk: about 800 MB for raw data, event stores and the LLM cache.
- API: an Anthropic API key for anything that calls the model. Every call goes through `src/pmem/llm.py`, which keeps
  a running total and stops before a call that would pass `llm.budget_usd` in `configs/default.yaml`. Each script also
  takes `--stop-at USD`.
- What we spent: $20.74 in uncached API calls over the whole project, of which $5.31 for the final evaluation (memory built once,
  then 3 answer seeds). Rebuilding the python-sdk memory from scratch, without the cache, re-bills extraction,
  verification and relation calls (several dollars). With the cache present, every rerun is free.
- Running the tests, the MCP server and the demo needs no API key once the memory store exists. The live demo itself
  uses the Claude Code CLI.

## Install

```bash
python3.12 -m venv .venv
```

```bash
.venv/bin/pip install -e ".[dev,figures]"
```

## Environment

Copy `.env.example` to `.env` (git-ignored) and fill in the keys. Never commit `.env`.

- `ANTHROPIC_API_KEY`: every LLM call goes through `src/pmem/llm.py`. The system model is `claude-haiku-5-5`. Question
  drafting uses `claude-sonnet-5-5` (only `scripts/draft_questions.py`).
- `GITHUB_TOKEN`: only needed to fetch data.

## Data

Raw data, event stores, the memory store and the LLM cache are not in git. `configs/repos.yaml` pins each
repository's HEAD sha, fetch range and windows, so the same data can be fetched again:

```bash
PYTHONPATH=src .venv/bin/python scripts/fetch_repo.py modelcontextprotocol/python-sdk --since 2025-12-01T00:00:00Z
```

```bash
PYTHONPATH=src .venv/bin/python scripts/normalize_repo.py python-sdk
```

(Use `litestar-org/litestar --since 2025-11-11T00:00:00Z` / `litestar` for the pilot repository.) Readable dumps of
both windows are committed: `data/pilot/<repo>/events.md` and `reversal_clues.md`. Details, folder contents and the
human check sheets: `data/README.md`.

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

1. `final_eval.py --dry-run` prints the planned runs and the estimated cost; without `--dry-run` it runs
   configurations 0, 1, 2, 3, 3L, 4, 5 and 5R with 3 answer seeds on both repositories, into
   `results/final-<repo>-s<seed>/`.
2. `final_report.py` writes:
   - `main_table.csv`: accuracy with 95% CIs, accuracy on changed answers, stale-answer rate, by question group;
   - `paired.csv`: paired bootstrap;
   - `by_category.csv`;
   - `cost.csv`;
   - `ablations.csv`.
3. `h3_figure.py` draws accuracy vs. tokens.

Other experiments and analyses (none of them calls the LLM unless noted):

- Ablations on synthetic histories: `scripts/run_synth.py` (LLM calls), results in `results/ablations/`.
- Rule-gated vs. LLM-only updates on real data: `scripts/h2_real.py`; `--score` scores the blinded decision sheet,
  results in `results/h2_real/`.
- Human scoring vs. the automatic judge: `scripts/human_agreement.py`, results in `results/human_scoring/`.
- Error trace: `scripts/error_trace.py`.
- Report figures: `PYTHONPATH=scripts:src .venv/bin/python scripts/report_figures.py` writes `report/figures/`.

## Demo (MCP server)

`src/pmem/mcp_server.py` is a read-only MCP server over the reconciled memory. Its five tools are
`get_project_state`, `get_history`, `who_changed`, `get_evidence` and `list_conflicts`; each takes an optional
`as_of` time and makes no LLM call.

1. Build the memory store (replays config 5 from the LLM cache; essentially free when the cache is present):

   ```bash
   PYTHONPATH=scripts:src .venv/bin/python scripts/build_memory.py --repo python-sdk --window eval --workers 6
   ```

2. Smoke test without an agent (about 15 s; prints the 5 tools and each scenario's raw tool output):

   ```bash
   HF_HUB_OFFLINE=1 PMEM_REPO=python-sdk PYTHONPATH=src .venv/bin/python scripts/mcp_smoke.py
   ```

3. Start an interactive Claude Code session whose only tools are the memory tools:

   ```bash
   bash demo/start.sh --model sonnet
   ```

4. Paste the prompts from `demo/prompts.json` in order. `docs/demo.md` lists, for each scenario, the expected tool
   calls and the expected answer (for example, as of 2026-02-01 the server class is `MCPServer`, which superseded
   `FastMCP` at the merge of PR #1951). `results/demo/` holds 12 recorded test runs, all correct, and the RAG answers
   for the same questions.

## Tests

```bash
.venv/bin/python -m pytest -q
```

97 tests: event normalisation and store, LLM client and budget, candidates, lookup and verifier, update rules and
rule fixes, parallel replay, auto labels, question import, synthetic generator and the MCP server. They need no API key and no network.

## Troubleshooting

| symptom | cause and fix |
|---|---|
| `BudgetExceeded` | the running total would pass `llm.budget_usd`; raise it in `configs/default.yaml` or pass a higher `--stop-at`, after checking the estimate with `--dry-run` |
| a rerun costs money | the cache key is the full request; a changed prompt, model, seed or config is a new call. Use the same seed to reproduce, a new seed and run id to measure variance |
| `missing data/memory/python-sdk.sqlite` from `demo/start.sh` | build the memory store first (Demo, step 1) |
| the first MCP call is slow or fails offline | the embedding model is downloaded on first use; run the smoke test once with the network on, then use `HF_HUB_OFFLINE=1` |
| `claude: command not found` | install the Claude Code CLI and log in, or point `CLAUDE_BIN` at it |
| fetching is slow | the fetcher sleeps when the GitHub rate limit runs low; every response is cached in `data/raw/`, so an interrupted fetch can be rerun and skips what it already has |

## Known limitations

- Two Python repositories and one model family; 20 hand-written questions.
- An LLM judge decides 18.9% of the answers (checked against 200 human scores).
- The memory does not track the file tree, so "does file X exist" questions are its weakest category.
- Duplicate records for one fact under different entity keys can leave an outdated record active.
- Memory upkeep costs about 13k tokens per event.
- Comments are seen in their final edited version; long diffs are truncated.

More in the report, section VIII.
