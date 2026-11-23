#!/usr/bin/env python
"""Project the main-experiment LLM cost from the pilot measurements in results/pilot/.

Measured inputs (files): extraction cost/event, RAG answer cost/question, tokens/event (count_tokens).
Everything else is an explicit assumption in ASSUME below; change it and re-run.

    python scripts/pilot_projection.py litestar --repos 2
"""
import argparse
import json
import sys
from pathlib import Path

import yaml

ASSUME = {
    "events_per_repo": 800,              # guide: 300-800 event window
    "checkpoints": 5,
    "questions_per_repo": 225,           # ~40 auto per checkpoint + ~25 manual
    "runs": 3,                           # temperature-0 calls hit the cache on runs 2-3; only sampled steps repeat
    "candidate_pairs_per_claim": 2.0,    # stage 4 step 2 output; unmeasured
    "relate_samples": 3,
    "relate_call_input_tokens": 1500,    # claim + candidate record + event excerpt; unmeasured
    "relate_call_output_tokens": 60,
    "verify_calls_per_claim": 1.0,       # text claims get one entailment call; unmeasured
    "verify_call_input_tokens": 600,
    "summary_every_events": 20,
    "summary_tokens": 1500,
    "judge_share_needing_llm": 0.5,      # factual questions are mostly string-matched
    "judge_call_input_tokens": 400,
    "no_memory_answer_cost_ratio": 0.1,  # config (0) has an empty context
    "full_context_cap_tokens": 100_000,  # cap config (1) to stay in the cheaper price tier (truncated=true)
    "context_window_tokens": 1_000_000,
    "ablation_tau_extra_samples": 2,     # C: 5 samples instead of 3 (one extra pass of relate)
    "ablation_answer_variants": 4,       # A, B, and 2 extra tau points answered with config (5)
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("repo_id")
    ap.add_argument("--repos", type=int, default=2)
    a = ap.parse_args()
    R = Path("results/pilot")
    ex = json.loads((R / f"{a.repo_id}_extract_full_summary.json").read_text())
    rag = json.loads((R / f"{a.repo_id}_rag_summary.json").read_text())
    tok = json.loads((R / f"{a.repo_id}_token_count.json").read_text())
    price = yaml.safe_load(Path("configs/default.yaml").read_text())["pricing"]["claude-haiku-5-5"]
    A = ASSUME

    def cost(inp, out):
        long_ = inp > price["long_context_threshold"]
        return (inp * (price["input_long"] if long_ else price["input"]) +
                out * (price["output_long"] if long_ else price["output"])) / 1e6

    n, q = A["events_per_repo"], A["questions_per_repo"]
    claims_per_event = ex["claims"] / ex["events"]
    tpe = tok["mean_tokens_per_event_window"]
    per_answer = rag["mean_cost_per_question_usd"]

    extract = n * ex["mean_cost_per_event_usd"]
    relate_once = n * claims_per_event * A["candidate_pairs_per_claim"] * A["relate_samples"] * cost(
        A["relate_call_input_tokens"], A["relate_call_output_tokens"])
    verify = n * claims_per_event * A["verify_calls_per_claim"] * cost(A["verify_call_input_tokens"], 20)
    relate = relate_once * A["runs"]
    summary = (n / A["summary_every_events"]) * cost(A["summary_tokens"] + A["summary_every_events"] * tpe, A["summary_tokens"])
    answers_2to5 = 4 * q * per_answer
    answers_0 = q * per_answer * A["no_memory_answer_cost_ratio"]
    cp_events = [n * k / A["checkpoints"] for k in range(1, A["checkpoints"] + 1)]
    full_unc = sum(cost(min(e * tpe, A["context_window_tokens"]), 100) for e in cp_events) / len(cp_events) * q
    full_cap = sum(cost(min(e * tpe, A["full_context_cap_tokens"]), 100) for e in cp_events) / len(cp_events) * q
    judge = 6 * q * A["judge_share_needing_llm"] * cost(A["judge_call_input_tokens"], 50)
    ablations = relate_once * A["ablation_tau_extra_samples"] / A["relate_samples"] + A["ablation_answer_variants"] * q * per_answer

    base = extract + relate + verify + summary + answers_2to5 + answers_0 + judge + ablations
    per_repo = {
        "extraction (measured unit cost)": extract, "relation classification x runs (assumed)": relate,
        "evidence verification (assumed)": verify, "rolling summary": summary,
        "answers configs 2-5 (measured unit cost)": answers_2to5, "answers config 0": answers_0,
        "judge": judge, "ablations A/B/C": ablations,
        "answers config 1, capped at 100k tokens": full_cap, "answers config 1, uncapped": full_unc,
    }
    out = {
        "measured": {"extract_cost_per_event_usd": ex["mean_cost_per_event_usd"],
                     "claims_per_event": round(claims_per_event, 3),
                     "answer_cost_per_question_usd_rag": per_answer,
                     "answer_input_tokens_per_question_rag": rag["mean_input_tokens_per_question"],
                     "tokens_per_event": tpe},
        "assumptions": A,
        "per_repo_usd": {k: round(v, 3) for k, v in per_repo.items()},
        "total_per_repo_usd_with_capped_full_context": round(base + full_cap, 2),
        "total_per_repo_usd_with_uncapped_full_context": round(base + full_unc, 2),
        f"total_{a.repos}_repos_usd_capped": round(a.repos * (base + full_cap), 2),
        f"total_{a.repos}_repos_usd_uncapped": round(a.repos * (base + full_unc), 2),
    }
    (R / f"{a.repo_id}_projection_{a.repos}repos.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
