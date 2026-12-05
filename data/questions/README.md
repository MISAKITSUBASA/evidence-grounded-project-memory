# Question files

**AI-drafted decision questions** (`<repo>_candidates.csv`, drafted from raw events by `scripts/draft_questions.py` with `claude-sonnet-5-5`, prompts in `prompts/draft_questions/`) enter the test set only after a member marks `keep=Y`; `scripts/questions_from_csv.py <repo> --candidates` writes them to `<repo>_ai.jsonl` with `label_source: ai_drafted_human_verified` and `drafted_by`. Raw model output and rows that failed the checks: `drafts/`. Results report this group separately from `manual` and `auto_git`.

**Manual questions are written in `<repo>_manual.csv` and converted with `scripts/questions_from_csv.py <repo>`; see `docs/ANNOTATION_HOWTO.md`.** The `<repo>.jsonl` file is generated from the CSV — edit the CSV, not the JSONL.

One file per repo: `data/questions/<repo_id>.jsonl`, one JSON object per line (PROJECT_GUIDE.md §5 stage 2).
`litestar.jsonl` starts empty; the 20 pilot questions are written **by the two members by hand** while reading
`data/pilot/litestar/events.md` (and `reversal_clues.md`), with each question timed in
`data/pilot/litestar/annotation_timing.csv`.

Target (revised 12/4): 10 per repo, 5 per member (rows 001–005 QT, 011–015 MZ): mostly factual (`workflow` / `impl_status` / `attribution`) plus 1–2 `decision` per member on topics not in `<repo>_candidates.csv`; at least 4 with `answer_changed: true` inside the window. The hand-written questions are the control group for the AI-drafted ones. Checkpoints are listed at the top of `events.md`; a question at a
checkpoint may only depend on events up to that checkpoint's seq.

Fields (all required unless marked optional):

| field | meaning |
|---|---|
| `qid` | `litestar-001`, … |
| `checkpoint` | the checkpoint `as_of` timestamp from `configs/repos.yaml` |
| `category` | `workflow` \| `decision` \| `impl_status` \| `attribution` |
| `question` | the question text |
| `answer` | gold answer as of the checkpoint (short) |
| `acceptable` | list of other accepted phrasings (may be `[]`) |
| `previous_answers` | list of `{"value": ..., "valid_until": <ts>}` — earlier answers that were true before; `[]` if none |
| `answer_changed` | `true` if the answer changed inside the window |
| `evidence_event_ids` | event ids from `events.md` that establish the answer |
| `label_source` | `manual` for these |
| `annotator` / `second_annotator` | initials; `second_annotator` may be `null` until review |

Example line (format only — not a litestar question):

```json
{"qid": "repoA-017", "checkpoint": "2026-06-30T00:00:00Z", "category": "decision", "question": "Which database does the project currently plan to use?", "answer": "PostgreSQL", "acceptable": ["Postgres"], "previous_answers": [{"value": "SQLite", "valid_until": "2026-05-12T00:00:00Z"}], "answer_changed": true, "evidence_event_ids": ["pr:412:merged"], "label_source": "manual", "annotator": "QT", "second_annotator": "MZ"}
```

Timing sheet: write `started_at` when you start reading for a question and `finished_at` when its JSON line is
final; `minutes` = the difference. The pilot report uses the mean minutes per question.
