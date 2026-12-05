#!/usr/bin/env bash
# From the event stores and the LLM cache to every table and figure in results/final/.
#
#   bash scripts/reproduce.sh             # uses data/events/*.sqlite and data/cache/llm.sqlite
#
# With a complete cache every LLM call is a cache hit, so this costs nothing. Without one, the
# runs make real calls and each step stops at the budget line (--stop-at, USD running total).
# The data itself is not in git: fetch it first (README.md, "Data").
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=scripts:src HF_HUB_OFFLINE="${HF_HUB_OFFLINE:-1}"
PY=.venv/bin/python
STOP="${STOP:-18}"

# 1. auto-labelled questions (git-derived, no LLM)
$PY scripts/gen_questions.py litestar --pilot
$PY scripts/gen_questions.py python-sdk --max-per-checkpoint 20 \
    --template-caps pr_status=6,issue_status=3,pr_merger=2,last_author=4,file_exists=3,file_deleter=2

# 2. hand-written and verified AI-drafted questions (CSV -> JSONL, with checks)
for repo in litestar python-sdk; do
  $PY scripts/questions_from_csv.py "$repo" || echo "($repo: hand-written sheet incomplete, skipped)"
  $PY scripts/questions_from_csv.py "$repo" --candidates || echo "($repo: candidate sheet has errors, skipped)"
done

# 3. main evaluation: every configuration x 3 answer seeds x both repos (frozen system)
$PY scripts/final_eval.py --stop-at "$STOP"

# 4. H2: synthetic ablations A/B/C, then real-data rule-gated vs LLM-only
$PY scripts/run_synth.py --eval proj1,proj2,proj3,proj4,proj5,proj6 --out results/ablations --stop-at "$STOP"
$PY scripts/run_eval.py --repo litestar --window pilot --configs 5A \
    --questions data/questions/litestar_pilot_auto.jsonl --run-id litestar-pilot-cfg5A --workers 6 --stop-at "$STOP"
$PY scripts/h2_real.py
[ -s data/pilot/python-sdk/decision_check.csv ] && $PY scripts/h2_real.py --score || true

# 5. tables and the H3 figure
$PY scripts/final_report.py
$PY scripts/h3_figure.py

# 6. error analysis trace (frozen runs; final_category is filled in by hand)
$PY scripts/error_trace.py
echo "done: results/final/"
