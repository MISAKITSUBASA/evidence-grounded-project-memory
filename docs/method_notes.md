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
