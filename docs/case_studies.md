# Case studies and the "reconciliation hurts" diagnosis

**Scope.** Everything here is dev-set analysis:

- the auto questions;
- 6 case questions written for this document (`data/questions/python-sdk_cases_dev.jsonl`);
- the stored memory of config 5.

The hand-written questions are the frozen test set; nothing here was tuned on them.

The auto questions have **no "decision" category**. They ask about PR/issue status, attribution and file existence. So
the auto-question tables say nothing yet about decision tracking, which is what reconciliation is for. The
hand-written decision questions are the real test.

## Verdict: why config 5 without the lookup did worse than append-only on python-sdk

Before the fixes, config 5 without the lookup (5n) scored 0.163 and config 4 (append-only) 0.325. Seventeen questions
were answered correctly only by config 4; four only by 5n. I went through all 17.

1. **A bug: closed-unmerged proposals disappeared** (fixed). This caused 14 of the 17; every one asked whether a PR was
   open, merged or closed without merging.
   - When a PR closed unmerged, its proposed records became `superseded` with no successor.
   - `context_for` skipped those records entirely. The skip was an earlier fix of mine against rendering them as
     "replaced by None".
   - The close event was never attached as evidence either, so memory kept no trace that the PR was closed.
   - Config 4 keeps every claim, so it still saw the PR.
   - Fix: the close event is attached, and such records render as `[REJECTED PROPOSAL: PR #N closed without merging
     at …]`, citing the close event.
2. **A rendering defect: the merge event hidden** (fixed). It caused 1 of the 17, PR #1928 (merged, answered "open").
   - The record was active because of the merge, but the context showed only its three oldest evidence ids, the
     `opened` event among them.
   - Records now show their first evidence id plus the two newest.
3. **A lifecycle limit: PR claims merged into records from other sources** (not fixed; a limitation). It caused 4 of
   the 17: the same PR, #1932, at all four checkpoints.
   - PR #1932's claims were added as evidence to a record created earlier from an issue comment (`r000020`, no
     `source_pr`).
   - When the PR closed, nothing marked that record, because closing only touches records created by the PR's own
     `pr_opened` event.
   - The extractor also produced a claim from the bare close event ("trailing slashes stripped (fixed)"), which the
     verifier correctly rejected as not entailed.
4. **File-existence questions** (3 of the 17): no claim states that a file exists. See the error analysis.

| | 4 append-only | 5n before | 5n after fix 1 (v2) | 5n after fixes 1–2 (v3, final) |
|---|---|---|---|---|
| python-sdk accuracy | 0.325 | 0.163 | 0.313 | 0.313 |
| python-sdk: only 4 right / only 5n right | | 17 / 4 | 8 / 7 | 8 / 7 |
| litestar accuracy | 0.455 | 0.468 | 0.494 | 0.481 |
| litestar: only 4 right / only 5n right | | 2 / 3 | | 3 / 5 |

Effect of each fix:
- **Fix 1 (closed proposals):** recovered 9 of the 17 python-sdk questions. It did not change config 5 *with* the
  lookup (0.909 / 0.900), because the lookup already answers status questions.
- **Fix 2 (evidence display):** fixed its target (PR #1928, stale → correct). It also turned three confident guesses
  into "unknown":
  - two hedged "likely no" file-existence answers that happened to be right, one of them for config 5 (python-sdk
    0.900 → 0.888);
  - one litestar status answer (5n 0.494 → 0.481).

  I kept fix 2: it shows the event that actually makes a record current, and those were lucky guesses.

Final runs: `results/litestar-pilot-cfg5-v6`, `results/python-sdk-auto-v3`. Spend for all fix reruns and the case
questions: $0.10.

**Conclusion.** Most of the gap was a bug in how closed proposals were rendered, not reconciliation discarding
information. After the fixes, config 4 and 5n are about even on the auto questions (python-sdk 0.325 vs 0.313,
8 vs 7 questions only one of them gets right; litestar 0.455 vs 0.481, 3 vs 5). Reconciliation neither clearly helps
nor clearly hurts on these questions, none of which is a decision question.

The fair comparison with the lookup on both sides is RAG + lookup (3L) against config 5 (`results/python-sdk-auto/comparison.json`):

| | 3L | 5 | only 3L right | only 5 right |
|---|---|---|---|---|
| litestar | 0.987 | 0.909 | 6 | 0 |
| python-sdk | 0.913 | 0.888 | 3 | 1 |

On these questions config 5 has no advantage, and on litestar it is behind. The three cases below locate where
reconciliation goes wrong on decision-like questions.

---

## After the general rule fixes F1–F4 (frozen system, `eval-freeze`)

The cases below led to four general rules, described in `docs/method_notes.md` §10. All four are on in the frozen
system. Final runs:
- `results/python-sdk-auto-v4`;
- `results/litestar-fixes-F1F2F3F4`;
- `results/python-sdk-cases-dev-v2`.

3 and 3L are unchanged, so their earlier runs are reused.

| config | litestar (77) | python-sdk (80) | dev cases, by hand (6) |
|---|---|---|---|
| 3 RAG | 0.935 | 0.725 | 5/6 |
| 3L RAG + lookup | **0.987** | **0.913** | 5/6 |
| 4 append-only | 0.455 | 0.325 | – |
| 5n reconciled, no lookup | 0.481 | 0.350 | 4/6 |
| 5 reconciled | 0.909 | **0.913** | 4/6 |
| 5R reconciled + RAG chunks | **0.987** | 0.888 | 4/6 |

Questions only one side got right:

| comparison | litestar | python-sdk |
|---|---|---|
| 3L vs 5 | 6 vs 0 | 2 vs 2 |
| 3L vs 5R | 0 vs 0 | 3 vs 1 |
| 4 vs 5n | 2 vs 4 | 5 vs 7 |

**What each fix did:**
- **litestar, cumulative series** (`results/litestar-fixes-{none,F1,F1F2,F1F2F3,F1F2F3F4}`): accuracy 0.909 at every
  step.
  - Only F1 fires: the 2 merge-vs-own-commit flags become `same_source` evidence.
  - F2–F4 never apply in this 100-event window.
- **python-sdk** (one replay with all four fixes; per-fix python-sdk replays did not fit the $12 stop line):
  - config 5: 0.888 → 0.913;
  - 5n: 0.313 → 0.350.
- **Decision counts on python-sdk:**
  - F1 turned 21 merge-vs-own-commit conflicts into evidence (flags 80 → 64);
  - F2 blocked 51 cross-PR supersedes;
  - F3 closed 543 proposals instead of 353 (proposed records at the end: 1,060 → 893);
  - F4 superseded 19 same-fact siblings.
- **Dev cases:**
  - B1 and B2 are now correct for 5, 5n and 5R: "still proposed, not merged", then "rejected: PR #1946 closed without
    merging on 2026-02-10".
  - C1 is still wrong for all three. F4 superseded two of the three stale "README documents v1" records (`r000115`,
    `r000118`). The third, `r000117`, was not among that claim's candidates, and at #1972's merge relate labelled the
    claim "main contains v2" *consistent* with it. Remaining cause: a relation-label error on top of extraction
    granularity (the README change was extracted as a fact about the branch).
- **5R does not beat 3L.** Splitting the 2,000-token budget between records and raw chunks matches 3L on litestar and
  is slightly below it on python-sdk.

**Overall, on these questions:**
- With the lookup on both sides, reconciled memory ties RAG + lookup on python-sdk and trails it on litestar.
- Without the lookup, reconciliation is now slightly ahead of append-only.
- Neither question set contains decision questions. The hand-written test set, run once on the frozen system, is the
  real test.

## Case studies (python-sdk)

All answers come from `results/python-sdk-cases-dev/`, with the same model, prompt and 2,000-token budget for every
config. **Grades are by hand.** The string judge graded config 5's wrong answer to C1 as correct, because the short
acceptable string "v2" matched "README.v2.md" in that answer. Record ids are from the stored config-5 run
(`results/python-sdk-auto-v2/5_reconciled_records.jsonl`, `_audit.jsonl`).

### Case A: an old decision superseded by a new one (FastMCP renamed to MCPServer). Demo scenario 2.

Raw evidence:
- `pr:1951:opened` (2026-01-24 13:55): "Rename `FastMCP` to `MCPServer`".
- Review and approval by a maintainer.
- `commit:65c614e48e83` and `pr:1951:merged` (2026-01-25 13:45). The commit renames `src/mcp/server/fastmcp/` to
  `src/mcp/server/mcpserver/` (git name-status).
- Later restated by `commit:f27d2aac055e` / `pr:2412:merged` (2026-04-09): the migration guide documents
  `mcp.server.fastmcp.*` → `mcp.server.mcpserver.*`.

| question (as of) | correct state | config 5 memory at that time | config 5 | RAG | 3L |
|---|---|---|---|---|---|
| A1: server class and module (2026-01-24 12:00) | FastMCP, `mcp.server.fastmcp` | nothing on the class name yet: the window starts 2026-01-22 and no event before 13:55 states it | abstain | abstain | abstain |
| A2: same (2026-02-01) | MCPServer, `mcp.server.mcpserver` (renamed in #1951) | `r000056` "rename FastMCP class to MCPServer" (proposed, from `pr:1951:opened`) **superseded** at 01-25 by `r000061` "Renamed FastMCP class to MCPServer; import path is mcp.server.mcpserver" (active; `commit:65c614e48e83`, `pr:1951:merged`). Audit: `SUPERSEDE all_conditions_met` (relation supersedes, agreement 1.0) at seq 1306; `ADD_EVIDENCE` at seq 1307. Also `r000110` "FastMCP is the latest API in the released PyPI package…" (proposed, from an issue comment; true for the release, not for main) | correct | correct | correct |

**Where it works.** Proposal, then merge, then the old state superseded, all with evidence. That is the intended
behaviour, and good for the demo.

**Where it is fragile.** The entity key is `fastmcp.mcp_server_attribute`, a key created for a different PR (#1946,
case B) and reused by the extractor. Retrieval still worked because the record's value text matches the question.
This key reuse is the root cause of case B.

### Case B: a proposed change that was NOT adopted (a public `mcp_server` property, PR #1946)

Raw evidence:
- `pr:1946:opened` (2026-01-24 02:23): adds a public `mcp_server` property to FastMCP, plus unrelated changes.
- `pr:1946:comment:3878895530` (2026-02-10): a maintainer closes it because it bundles unrelated changes and has no
  linked issue.
- `pr:1946:closed` (2026-02-10 16:02).

| question (as of) | correct state | config 5 memory at that time | config 5 | RAG | 3L |
|---|---|---|---|---|---|
| B1: adopted? (2026-01-26) | No; still an open, unmerged proposal | `r000051` "public mcp_server property added to FastMCP" (proposed, `source_pr` 1946) was **superseded at 01-25 by `r000062`** (the rename). Audit seq 1306: `SUPERSEDE all_conditions_met` against `r000051`, relation supersedes, from `commit:65c614e48e83` | **wrong**: "No … superseded on 2026-01-25 when FastMCP was renamed" | correct: "only shown as opened" | correct |
| B2: adopted? (2026-02-11) | No; closed without merging on 02-10 | same. At the close (seq 1776), `CLOSE_PROPOSED` found no proposed record of #1946 left except `r000050`; the close event's own claim "closed without merge; proposed public mcp_server attribute" was **REJECTED (not_entailed)** | **wrong**: "superseded … by the MCPServer rename" | correct: "closed on 2026-02-10 without being merged" | correct |

**Error locus.** Two steps went wrong:
1. **Entity matching.** The rename claims of #1951 were filed under the key `fastmcp.mcp_server_attribute`, which was
   created for #1946's property.
2. **The update rule.** Relate labelled the rename "supersedes" the property proposal. The rules allowed it (commit,
   authority 4, later, agreement 1.0), so an *unmerged proposal from another PR* was marked superseded by an
   unrelated merge.

The consequences:
- The memory implies the proposal was in force until 01-25.
- The later close could not record the rejection, because the record was no longer `proposed`.
- The one claim that stated the rejection was rejected by the entailment check. It likely failed because the close
  event has no body and the claim's span was the title.

The verbatim answer "No" is right in both questions; the stated state is wrong.

**Not fixed** (it is not a clear bug, and changing it would be tuning on the dev set). Two possible rules for the
limitations section:
- A merge should not supersede a `proposed` record from a different PR; at most flag it.
- A bare `pr_closed` should record "closed without merging" deterministically, as the lookup already does for status
  questions.

### Case C: an effective change later reverted, twice (README.md documents v1 or v2)

Raw evidence, from git on main (`git log --first-parent -- README.md`) plus events:
- 2026-01-25, #1951: README.md documents the v2 API (MCPServer).
- 2026-01-29 20:03, #1971 (`commit:2137c8fbdb6b`): "fix: revert README to v1.x documentation on main". v2 docs moved to
  README.v2.md.
- 2026-01-30 12:11, #1972 (`commit:21822053df54`), "Support different transports in Client". It **re-introduced v2
  content into README.md** (70 MCPServer mentions), apparently by accident, with a "main contains v2 (pre-alpha)"
  banner.
- `issue:1975:comment:3823419514` (01-30): "README reverted; should not include MCPServer".
- 2026-02-12 16:22, #2045 (`commit:1e0b5c04792c`): "fix: revert README.md to v1 documentation", plus a pre-commit hook
  that freezes README.md.

| question (as of) | correct state | config 5 memory at that time | config 5 | RAG | 3L |
|---|---|---|---|---|---|
| C1: v1 or v2 docs? (2026-02-05) | **v2** (re-introduced by #1972) | Several near-duplicate records for one fact, all saying README.md documents v1: `r000115`, `r000117`, `r000118` (from #1971 and its commit). At #1972's commit, the claim "main branch contains v2 of the SDK (pre-alpha); v1.x remains recommended" **superseded only `r000115`**; `r000117`/`r000118` stayed active. At #1972's merge the same claim was **FLAGGED lower_authority** against `r000118`, and the issue comment was **FLAGGED lower_authority** too | **wrong**: "v1.x docs … though a later unresolved conflict entry exists" (string judge said correct; by hand, wrong) | **correct**: cites the commit `21822053df54` banner | correct |
| C2: same (2026-02-13) | v1 (reverted again by #2045) | `r000291` "README.md documents v1.x (stable); v2 docs live in README.v2.md; README.md frozen" (active, `commit:1e0b5c04792c`). Plus **3 FLAGGED near-duplicates** from `pr:2045:merged` (one `PROMOTED_FLAG`, two `FLAG`), all `lower_authority` against `r000117`. That record says the same thing but came from the Jan 29 revert *commit* (authority 4, vs 3 for a merged PR) | correct, mentions "conflicting records" | correct | correct |

**Error locus.**
1. **Fragmented entity/attribute keys.** One fact ("what README.md documents") lives in three active records under
   `docs.main_branch_version` with different attributes (`choice`, `policy`, `status`). A supersede hits only the one
   candidate it is compared with, so the others stay active and outvote the change at answer time.
2. **The re-introduction was captured, but as a different fact.** The extractor read #1972's change as a fact about
   the branch ("main contains v2"), not a statement that README.md now documents v2. The README edit was incidental
   to that PR.
3. **The PR merge conflicts with its own commit** (systematic). A squash merge produces a commit event (authority 4)
   and a `pr_merged` event (authority 3) with the same time. Claims from the merge are compared with records just
   created from the commit and fail `lower_authority` (and often `not_later`), producing flags for a non-conflict.
   - This accounts for **12 of the 80 FLAG decisions on python-sdk and 2 of 4 on litestar**: flags on a `pr_merged`
     event against a record from the same PR's commit.
   - It inflates `list_conflicts` and the FLAG half of the decision check sheet; checkers should expect those rows to
     be "N".

**Not fixed**, documented as limitations:
- Merging duplicate records for one fact (no record merge step).
- Treating a PR's merge event and its commit as one source.

---

## What this says for the report

- On these three decision-like cases, raw-event retrieval (RAG / 3L) beat the reconciled memory: 5 of 6 vs 2 of 6 by
  hand. Its failures are not hallucinations. Each one traces to one of three steps, and each is visible in the audit
  log:
  - entity key reuse or fragmentation (B, C);
  - a supersede rule applied to a proposal from another PR (B);
  - PR-merge vs commit double counting (C).
- What reconciliation adds, where it works (A, and the closed-proposal fix): an explicit, inspectable change history.
  An old record is marked superseded with the event that superseded it. RAG cannot give that, though RAG answered
  these questions correctly anyway.
- These are 6 dev questions; no accuracy claim should rest on them.
