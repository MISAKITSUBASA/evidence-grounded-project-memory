# Method notes: changes after the pilot

Each change below is a config flag or a separate variant, so the report can state its effect. Numbers come from
the files named in each section.

## 1. Evidence verifier scope (`verify_scope: event | span`, default `event`)

- **Unchanged:** the verbatim check. The quoted span must appear in the event diff (code claims) or in its title and
  body (text claims), ignoring whitespace and case.
- **Changed:** what the LLM entailment check reads.
  - `span` is the original strict check: it reads only the quoted span.
  - `event` (the default) reads the whole event, truncated at 8,000 characters, with the span marked as the anchor.
- **Why:** on the litestar pilot, `span` rejected 50 of 117 claims as `not_entailed`. Most of them combine several
  points from one event, but the check saw only a one-line span.
- **Effect on the litestar pilot:**
  - With `event`, 41 claims went from reject to accept and 3 went the other way.
  - The members' spot-check sheet is `data/pilot/litestar/verifier_spotcheck.csv`.
  - Accuracy without the lookup rose from 0.351 to 0.455.
  - Source: `results/litestar-pilot-cfg5-v2/comparison.json`.

## 2. Deterministic metadata lookup (guardrail i)

- **What:** at answer time, config 5 adds fact lines computed from the event stream itself, not from extracted
  records. They cover:
  - PR state, author, merger and approvers;
  - issue state;
  - the latest commit author for a path;
  - who deleted a path.
- **Time isolation:** only events already ingested with `ts <= as_of` are used, and commit time is the merge time.
- **Citations:** every fact line cites its event ids.
- **Out of scope:** file existence; that stays with memory.
- **Ablation:** `5_reconciled_nolookup`.
- **Caveat:** the auto questions come from templates over the same metadata, so the lookup's gain on them is close to
  guaranteed. The members' hand-written questions are the real test.

## 3. Citation post-check (all configurations)

- **Rule:** a cited id is kept only if it is an event id present in the context bundle.
- **One repair:** a copied event header such as `[pr:1:merged | ts | kind | actor]` is cut down to its id.
- **Never:** no id is ever added.
- **Flag:** an answer whose citations all fail is kept and marked `citations_invalid`.
- **Format change in configs 4 and 5:** record contexts now start each line with `[events: ...]`, and record ids no
  longer appear.
- **Source:** `results/litestar-pilot-cfg5-v3/citations.json`.

## 4. Entity-key cap in extraction (`extract_key_cap: 200`)

- **Background:** the extraction prompt lists existing entity keys so the model reuses them. Over a 3,500-event window
  that list grows to thousands of keys.
- **Rule:**
  - At or below the cap, every key is listed, as before. The litestar pilot never reached it (22 keys).
  - Above the cap, the prompt lists the keys that share the most word tokens with the event's title, body and file
    paths (ties go to the most recent key). The rest of the 200 slots are filled with the most recent keys.
  - Selection is deterministic.
- **Logging:** the number of events where the cap applied is in each run's `summary.json`, under `extract_key_cap`.
- **python-sdk (3,500 events):** the cap applied on 1,676 events; the run ended with 350 keys.
- **Alternative not used:** ranking keys with the bge embedding used for candidate retrieval would keep the two steps
  consistent, but it was not needed for this round.

## 4b. Relate candidate cap (`relate_candidate_cap: 5`)

- **Background:** each candidate record costs n relate calls, and n is 3. The exact `(entity, attribute)` match list
  grows without bound on a long window. On python-sdk, uncapped, candidates averaged about 6 per claim early on and kept
  growing, which projected config 5 past the $12 stop line.
- **Rule:** at most 5 candidates per claim, taking the newest exact matches first, then embedding matches by
  similarity.
- **Logging:** how often the cap applies is in `summary.json`, under `relate_candidate_cap`, as
  `claims_with_candidates` and `claims_capped`.
- **Effect on litestar:** the cap applied on 45 of 104 claims that had candidates. Accuracy changed by one question per
  variant:
  - config 5: 0.922 → 0.909;
  - 5_reconciled_nolookup: 0.455 → 0.468.
  - Source: `results/litestar-pilot-cfg5-v4`.
- **python-sdk:** the cap applied on 1,612 of 3,008 claims that had candidates (`results/python-sdk-auto/summary.json`).

## 5. Evaluation window for a long history (python-sdk)

- **Score:** 3 × reversal-title clues + 3 × reopened items + PRs closed without merging + issues/PRs opened and closed
  inside the window.
- **Why two steps:** fetching per-item details (issue timelines, PR reviews) for a whole year is slow. So:
  1. Pick the best window on a provisional store built without those details.
  2. Fetch details only for items active in that window, renormalize, and pick again inside that range.
- **Details:** `data/pilot/python-sdk/window.md`.

## 6. Parallel calls (no effect on results)

- **Config 5** with `--workers N`: an event's claims are verified concurrently, and a claim's relate calls (all
  candidates × samples) run concurrently. Reconciliation itself stays sequential in event and claim order, so every
  decision is the same as with one worker. Test: `tests/test_scale.py`.
- **LLM client:** thread-safe. The budget gate also counts the worst case of calls still in flight.
- **Prefetch:** `scripts/prefetch_claims.py` fills the cache with the claim stream and verification calls before
  configs 4 and 5 run. The calls are byte-identical, so it changes no result.
- **Relate samples stay at 3:** Haiku 5.5 does not accept a temperature, but the samples are not always identical.
  On the litestar pilot, 11 of 106 relate decisions had agreement 2/3.

## 7. Reporting notes

- **Reruns hit the cache.** The LLM disk cache is keyed on the full request (model, system prompt, messages,
  temperature, max_tokens, seed, schema, effort). An identical rerun is served from the cache and gives identical output
  at no cost. A rerun meant to measure variance must change the seed (and use a new run id); otherwise it measures
  nothing.
- **Shared extraction cost.** Configs 4 and 5 share the extraction cache, as do 5 and 5_reconciled_nolookup for
  everything except answering. Billed cost lands on whichever ran first. For per-config cost, use tokens including cache
  hits (`llm_usage_by_tag[*].token_cost_usd`, `extract_tokens_in_out_incl_cache`), not the billed amount.
- **Usage overcounting.** When several processes write to one results directory, a configuration's
  `llm_usage_by_tag` can include other processes' calls. Billed spend per round is taken from the usage table by run
  id (`scripts/compare_repos.py`).

## 8. Closed proposals stay visible (bug fix, 2026-12-04)

- **The bug:** when a PR closed without merging, its proposed records became `superseded` with no successor, and
  `context_for` dropped them entirely. That skip was an earlier fix to stop showing them as "replaced by None". The close
  event was not attached as evidence either, so the fact that the proposal was rejected vanished from config 5's
  memory.
- **Effect on python-sdk:** of the 17 questions only config 4 got right (vs 5_reconciled_nolookup), 14 were "is PR #N
  open, merged or closed?" for PRs closed without merging.
- **The fix:**
  - The close event is attached as evidence.
  - At or after the close, such records are shown as `[REJECTED PROPOSAL: PR #N closed without merging at ts]`,
    citing the close event. Before it they still show as `[PROPOSED, not merged]`.
- **Before/after:** see `docs/case_studies.md`.
- **Known limit:** record evidence has no timestamp. Evidence lists are only as-of-correct when the store holds no
  events after `as_of`. That is always true in the eval loop (questions are asked right after the checkpoint event).
  For as-of queries on a full store (the MCP demo), evidence must be filtered by event time.

## 9. Evidence ids shown per record (fix, 2026-12-04)

- **Before:** a record showed its three *oldest* evidence ids. For a long-lived record this hid the event that made it
  current. Example: PR #1928's record was active because of the merge, but only `pr:1928:opened` was visible, so the
  model answered "open".
- **Now:** the first evidence id plus the two newest.
- **Effect:** it fixed that question but turned three hedged guesses into "unknown". Net:
  - python-sdk config 5: 0.900 → 0.888;
  - python-sdk 5n: 0.313 → 0.313;
  - litestar 5n: 0.494 → 0.481.
- **Final runs:** `results/litestar-pilot-cfg5-v6`, `results/python-sdk-auto-v3`. Details are in `docs/case_studies.md`.

## 10. General rule fixes after the dev analysis (`rule_fixes: [F1, F2, F3, F4]`)

They come from the dev cases in `docs/case_studies.md`. Each is a general rule, switchable in config for before/after
runs, and tested in `tests/test_rule_fixes.py`.

- **F1: a PR's merge and its own squash commit are one source.**
  - The merge event (`pr_merged`, authority 3) and its squash commit (authority 4, same timestamp) describe one
    change. Before, a claim from the merge compared against a record from its own commit failed `lower_authority` /
    `not_later` and was FLAGGED. That was 12 of 80 flags on python-sdk.
  - Now, when a `pr_merged` or commit claim meets a record whose evidence includes the same PR's commit or merge
    event, the decision is ADD_EVIDENCE (reason `same_source`) instead of FLAG or SUPERSEDE.
  - Rule mode only.
- **F2: no supersede across PRs.**
  - A merge or commit no longer SUPERSEDEs a `proposed` record whose `source_pr` is a different PR. The new claim
    becomes its own record (reason `other_pr_proposal`), and the other PR's proposal stays `proposed` until that PR is
    merged or closed (case B).
  - The PR's own merge still promotes its proposals as before.
  - Rule mode only.
- **F3: closing a PR closes everything resting on it.**
  - On `pr_closed` without a merge, every `proposed` record that cites any event of that PR is closed. Before, only
    records created by the PR's `pr_opened` event were closed. Now it includes records the PR's claims were added to
    as evidence (case: PR #1932).
  - The close is deterministic and does not depend on a claim extracted from the bare close event.
  - Closed records render as `[REJECTED PROPOSAL: PR #N closed without merging at ts]`, where N comes from the close
    event.
- **F4: superseding takes same-fact siblings with it.**
  - When a claim SUPERSEDEs its best candidate, every *other* candidate that meets all of these is superseded by the
    same new record (audit reason `sibling_of:<record>`):
    - it has the **same entity key**;
    - it is **active**;
    - relate already labelled it `supersedes` or `contradicts`;
    - it **passes the same rules** (later, authority, agreement, F1, F2).
  - "Same fact" is therefore decided by the existing relate result on that pair. There are no new LLM calls and no
    string heuristics.
  - Only candidates are considered, so the relate candidate cap (5) bounds it (case C).

## 11. Config 5R: reconciled memory plus raw events

- **Context:**
  - the lookup facts, as in 3L and 5 (outside the budget in all three);
  - config 5's records with their change-history markers, within 1,000 tokens;
  - RAG event chunks, within 1,000 tokens.
- **Budget:** the same 2,000-token budget as 3L, with the same answer prompt and citation post-check.
- **Implementation:** `src/pmem/memory/hybrid.py`.

## 12. Evaluation freeze (git tag `eval-freeze`, 2026-12-04)

The system as tagged is the one the hand-written test set runs on. No system change happens before that run.

**Changed after the dev analysis, and why.** Everything below came from the pilot, the auto questions, the 6 dev case
questions and the synthetic data. None of it came from the hand-written questions.

| change | why | where |
|---|---|---|
| verifier scope `event` (was `span`) | the span-only check rejected claims that combine points of one event | §1 |
| deterministic metadata lookup (guardrail i) | attribution and status come from git/PR metadata | §2 |
| citation post-check, event ids first in record contexts | models cited record keys | §3 |
| `extract_key_cap` 200, `relate_candidate_cap` 5 | cost and prompt size on a 3,500-event window | §4, §4b |
| closed-unmerged proposals stay visible as rejected | a rendering bug dropped them; 14 of 17 5n-vs-4 losses | §8 |
| first plus two newest evidence ids shown | the merge event was hidden for long-lived records | §9 |
| rule fixes F1–F4 | dev cases B and C, and merge-vs-own-commit flags | §10 |
| config 5R (memory + RAG chunks) | asked for as a hybrid comparison | §11 |

**Frozen settings:**

| setting | value |
|---|---|
| model | claude-haiku-5-5, effort low |
| `verify_scope` | event |
| `extract_key_cap` | 200 |
| `relate_candidate_cap` | 5 |
| `rule_fixes` | F1–F4 |
| τ | 2/3, with 3 relate samples |
| context budget | 2,000 tokens (5R: 1,000 records + 1,000 chunks) |
| `full_context_max_tokens` | 80,000 |
| judge | string match, then LLM judge |

**Final evaluation plan:**
- Run each main config 3 times with different seeds (and run ids). An identical rerun is a cache hit, so the seed must
  change.
- Report bootstrap confidence intervals over questions.
- The seed: `scripts/run_eval.py --seed N` changes the answer-stage seed (default 0 reproduces every earlier result from
  the cache). Memory construction (extraction, verification, relate) keeps its cached calls, so the 3 runs measure
  answer and judge variance on a fixed memory, not variance of memory construction. Re-seeding the memory pipeline
  would re-bill relate and extraction: about $3–4 per python-sdk replay.
- Spend so far is $11.67 of a $12 stop line. The 3-seed plan needs the budget raise the members asked for, confirmed by
  Qian directly; see the session report.

## 13. Improvement round "freeze v2" (2026-12-05): no change survived

The members approved one improvement round, with a deadline of 12/7, driven by the error analysis. Each change was
measured on a **development set** and kept only if it clearly helped. No configuration was run on the test questions
(AI-drafted candidates, hand-written questions) during this round.

**Development set:**
- 41 decision questions in `data/questions/python-sdk_dev.jsonl`: 42 drafted from raw events by
  `scripts/draft_questions.py --dev` (claude-sonnet-5-5), 1 rejected and 5 fixed. They are on threads disjoint from
  every test candidate and from the dev case studies. They were checked against the raw events by the coding agent,
  not by the members (`label_source: ai_drafted_dev`).
- The 6 case-study questions (`python-sdk_cases_dev.jsonl`).
- The 6 synthetic projects with exact gold labels.
- Drafting the dev set cost $0.89.

**v1 baseline on the 41 dev decision questions** (`results/dev-v1`, auto-judged): 3L 21 correct, 5 22, 5R 26. Of
config 5's 19 misses, 18 have a gold evidence event in the answer context. The record either lacks the specific detail
(a technique proposed in a review comment, the stated reason a PR was closed) or holds it only as a superseded or
proposed record.

| change | what was tried | dev-set effect | decision |
|---|---|---|---|
| (c) timeline rendering | `render_mode: timeline`: records grouped by entity, oldest first, with their status at the question time | 5: 22 → 21 (2 gained, 3 lost, more abstentions); 5R: 26 → 24 (more stale answers) | off (`render_mode: flat`) |
| (b) relate model, Haiku effort high | `relate_effort: high`, 6 synthetic projects | incorrect overwrite 0.175 (7/40) → 0.194 (7/36); final state 0.89 → 0.81; conflict P/R same | not kept |
| (b) relate model, Sonnet, 1 sample | `relate_model: claude-sonnet-5-5`, `relate_samples: 1`, effort low | overwrite 0.175 → 0.182 (6/33); final state 0.89 → 0.84; conflict P 0.79 → 0.80 | not kept |
| (a) record consolidation | not built | offline check on the frozen python-sdk run: the most similar same-entity record pairs (cosine ≥ 0.9) are mostly the old and new states of one fact (e.g. "AuthorizationErrorCode is missing 'invalid_target'" vs "invalid_target added", 0.93). Grouping by similarity would supersede the new fact. A safe version needs extra relate calls against every same-entity record, which F4 already does within the 5 candidates. | dropped |
| (d) entity-key hygiene | not built | changing the extraction prompt invalidates the extraction cache: a full python-sdk re-extraction plus verification and relate is about $15 | dropped (cost) |

**Result: freeze v2 = v1.** The system at `eval-freeze` is unchanged. The new switches (`render_mode`, `relate_model`,
`relate_effort`, `relate_samples`) default to the frozen behaviour, and with the defaults the cache keys are identical.
The test set therefore runs once on the frozen system; there is no separate v2 run.

- **Cost of the round:** $2.33 (dev drafting $0.89, synthetic relate variants $1.32, dev answers $0.12).
- **Caveats:**
  - The dev set is small (41 questions), and one run per variant gives differences of 1–2 questions, within noise.
  - The synthetic projects have clean entity keys, so they cannot show a relate model fixing key reuse.
  - The null result is what the report should state: in our setting, neither more thinking nor a 20× more expensive
    model for relation labels, nor a history view at answer time, improved decisions or answers.
