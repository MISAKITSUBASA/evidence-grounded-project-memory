# Data

All data comes from two public, MIT-licensed GitHub repositories, read through the GitHub API. Nothing is written to
those repositories.

| repository | role | window | events |
|---|---|---|---|
| `litestar-org/litestar` | pilot | 2026-05-10 to 2026-05-17 | 100 |
| `modelcontextprotocol/python-sdk` | main evaluation | 2026-01-22 to 2026-06-03 | 3,500 |

`configs/repos.yaml` pins each repository's HEAD commit, fetch range and windows, so the same data can be fetched
again.

## What is in git and what is not

| folder | in git | contents |
|---|---|---|
| `raw/` | no (about 490 MB) | API dumps from `scripts/fetch_repo.py` |
| `events/` | no (about 40 MB) | one SQLite event store per repository, from `scripts/normalize_repo.py` |
| `memory/` | no (about 3 MB) | the reconciled memory used by the MCP demo, from `scripts/build_memory.py` |
| `cache/` | no (about 240 MB) | the LLM disk cache; a repeated call is served from here for free |
| `pilot/<repo>/` | yes | readable dumps of each window (`events.md`, `events_index.csv`, `reversal_clues.md`, `window.md`), and the human check sheets with their keys |
| `questions/` | yes | all test and development questions; see `questions/README.md` |
| `synth/` | yes | 6 synthetic projects with exact labels (`projN.jsonl`, `projN.gold_state.json`), from `src/pmem/synth/generate.py` |

## Rebuild the event stores

Needs `GITHUB_TOKEN` in `.env`. Fetching takes a while (rate limits); normalising is fast.

```bash
PYTHONPATH=src .venv/bin/python scripts/fetch_repo.py modelcontextprotocol/python-sdk --since 2025-12-01T00:00:00Z
```

```bash
PYTHONPATH=src .venv/bin/python scripts/normalize_repo.py python-sdk
```

For the pilot repository use `litestar-org/litestar --since 2025-11-11T00:00:00Z` and `litestar`.

## Preprocessing and limits

- Events are kept between `fetch_since` and the fetch time. Comments and reviews by bots (GitHub bot accounts,
  `[bot]` logins, and any login in `bot_logins` in `configs/repos.yaml`) are dropped; bot commits are kept and marked.
- Each event keeps its id, time, actor, kind and text. Commits keep the message, changed paths and a truncated diff.
- Comments are stored in their final, edited version. `author_association` is the role at fetch time, not at the time
  of the event.

## Human check sheets (`pilot/<repo>/`)

| file | what was checked | key |
|---|---|---|
| `human_scoring.csv` | 100 sampled answers per repository, scored blind | `human_scoring_KEY.csv` |
| `decision_check.csv` (python-sdk) | 70 update decisions: does the new claim replace the old record? | `decision_check_key.csv` |
| `verifier_spotcheck.csv` (litestar) | 54 claims whose verifier verdict changed or stayed rejected | in the sheet |
| `claims_entity_check.csv` (litestar) | 30 entity keys | in the sheet |

Scores from these sheets: `scripts/human_agreement.py` (answers) and `scripts/h2_real.py --score` (decisions).
