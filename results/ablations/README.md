# Ablations A/B/C on synthetic histories (H2)

- **Data:** 6 seeded synthetic projects (`data/synth/proj1..6`, 63 to 100 events each, 538 events in all), with exact
  gold relations and gold final state.
- **System:** the frozen config 5 (`configs/default.yaml`: event-scope verifier, relate candidate cap 5, rule fixes
  F1–F4).
- **Variants** (one change each, from `scripts/run_synth.py`):
  - full: rules, τ = 2/3, 3 samples;
  - A: LLM-only decision;
  - B: no evidence verification;
  - C: τ ∈ {0.4, 0.6, 0.8, 1.0} with 5 samples.
- **Rates are pooled** (sums of counts over the six projects). The range column gives the per-project min and max.
- **Files:** `summary.json` (with raw counts), `summary.md`, `proj*_ablations.json`.
- **Cost:** $0.30 for all six projects and seven variants. Extraction and verification are shared across variants
  through the cache.

| variant | incorrect overwrite | per project | supersedes | missed supersede | conflict P | conflict R | final state correct |
|---|---|---|---|---|---|---|---|
| full (rules) | **0.175** (7/40) | 0.11–0.25 | 40 | **0.00** (0/18) | 0.79 | 0.88 | **0.89** (33/37) |
| A: LLM-only | 0.853 (29/34) | 0.80–1.00 | 34 | 0.72 (13/18) | 0.93 | 0.65 | 0.73 (27/37) |
| B: no verification | 0.213 (10/47) | 0.20–0.25 | 47 | 0.00 | 0.75 | 0.90 | 0.89 |
| C: τ = 0.4 | 0.175 | 0.11–0.25 | 40 | 0.00 | 0.79 | 0.88 | 0.89 |
| C: τ = 0.6 | 0.175 | 0.11–0.25 | 40 | 0.00 | 0.79 | 0.88 | 0.89 |
| C: τ = 0.8 | 0.154 (6/39) | 0.11–0.25 | 39 | 0.00 | 0.79 | 0.88 | 0.89 |
| C: τ = 1.0 | 0.154 (6/39) | 0.11–0.25 | 39 | 0.00 | 0.79 | 0.88 | 0.89 |

## Reading

- **H2 (rule gating vs LLM-only): supported on synthetic data.**
  - LLM-only overwrites wrongly about 5× as often (0.85 vs 0.18). The per-project ranges do not overlap (0.80–1.00 vs
    0.11–0.25).
  - LLM-only also *misses* 72% of the supersedes that should happen. In the synthetic histories most true changes
    arrive as an unmerged PR first and are adopted on merge. Rule mode routes them through `proposed` → promote; the
    LLM-only decision acts on the first claim instead.
  - Final state is right for 89% vs 73% of entities.
  - The only metric where LLM-only does better is conflict-detection precision (0.93 vs 0.79), at much lower recall
    (0.65 vs 0.88).
- **B (verification off):** more supersedes (47 vs 40), more of them wrong (10 vs 7), lower conflict precision
  (0.75 vs 0.79), and the same final state. The effect is small and in the expected direction. The synthetic events
  contain few unsupported claims.
- **C (τ sweep): almost no effect.** Haiku 5.5 does not accept a temperature, so the 5 samples nearly always agree. Only
  τ ≥ 0.8 removes one wrong supersede (7 → 6 of about 40). Agreement is not an informative confidence signal with this
  model; the report should say so rather than present a curve.

## Caveats

- **Small counts:** 40 supersede decisions, 18 events where a supersede is correct, 37 final-state entities. Treat
  differences of one or two decisions (B, C) as noise. Only A's gap is large and consistent across all six projects.
- **Synthetic data is easier than real repositories:** clean PR lifecycles and unambiguous entity keys. The real-repo
  case studies (`docs/case_studies.md`) show failure modes these histories do not exercise: entity-key reuse and
  fragmentation.
- **Earlier numbers:** the proj1-only run in `results/synth/` predates the candidate cap and rule fixes.
