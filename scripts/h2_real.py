#!/usr/bin/env python
"""H2 on real repositories: rule-gated updates (frozen config 5) vs LLM-only updates (ablation A). No LLM calls.

    PYTHONPATH=scripts python scripts/h2_real.py                 # counts -> results/h2_real/
    PYTHONPATH=scripts python scripts/h2_real.py --sheet         # also the blinded python-sdk decision check sheet
    PYTHONPATH=scripts python scripts/h2_real.py --score         # after the members labelled the sheet

Two comparisons:
  replay          a full config-5 run with rule_mode=llm_only (run_eval.py --configs 5A). Its store diverges from the
                  frozen run, so the counts compare whole trajectories. Done for litestar; for python-sdk only if a
                  5A run directory exists (it costs several USD of new relate calls).
  counterfactual  every decision point of the FROZEN run, re-decided from its own relation label alone (what
                  decide_llm_only would return at that point, same store state, same candidates). Free, both repos.
                  It counts first-step decisions only; the LLM-only run would then evolve differently.

The blinded sheet (data/pilot/python-sdk/decision_check.csv) mixes, from the frozen run python-sdk-auto-v4:
  - rule SUPERSEDE decisions (incl. PROMOTED_SUPERSEDE),
  - rule FLAG decisions (incl. PROMOTED_FLAG),
  - LLM-only-only supersedes: points where the relation label was "supersedes" but the rules did not supersede
    (ADD_PROPOSED for an unmerged PR, FLAG, ADD_NEW, ...),
shuffled, with no column saying which system decided. The key is data/pilot/python-sdk/decision_check_key.csv.
Members label whether the new claim really replaces the old record; --score turns that into incorrect-overwrite rates
for both systems, weighting each stratum by its size in the run.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

import yaml

from pmem.events.store import EventStore
from pmem.memory.rules import decide_llm_only

RUNS = {
    "litestar": {"frozen": "results/litestar-fixes-F1F2F3F4", "llm_only": "results/litestar-pilot-cfg5A"},
    "python-sdk": {"frozen": "results/python-sdk-auto-v4", "llm_only": "results/python-sdk-auto-5A"},
}
OUT = Path("results/h2_real")
SHEET = Path("data/pilot/python-sdk/decision_check.csv")
KEY = Path("data/pilot/python-sdk/decision_check_key.csv")
N_SUP, N_FLAG, N_LLM = 30, 20, 20
LABELS = "replaces / conflict / consistent / unrelated / unclear"


def base(d: str) -> str:
    return d.removeprefix("PROMOTED_")


def audit(run_dir: str, name: str) -> list[dict] | None:
    p = Path(run_dir) / f"{name}_audit.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else None


def counts(rows: list[dict]) -> dict:
    c = Counter(base(r["decision"]) for r in rows)
    return {"SUPERSEDE": c["SUPERSEDE"], "FLAG": c["FLAG"], "ADD_PROPOSED": c["ADD_PROPOSED"],
            "ADD_NEW": c["ADD_NEW"], "ADD_EVIDENCE": c["ADD_EVIDENCE"], "decision_points": sum(c.values())}


def counterfactual(rows: list[dict]) -> dict:
    pts = [r for r in rows if r["relation"]]
    rule = Counter(base(r["decision"]) for r in pts)
    llm = Counter(decide_llm_only(r["relation"])[0].value for r in pts)
    llm_only_sup = [r for r in pts if r["relation"] == "supersedes" and base(r["decision"]) != "SUPERSEDE"]
    rule_only_sup = [r for r in pts if base(r["decision"]) == "SUPERSEDE" and r["relation"] != "supersedes"]
    return {"decision_points_with_relation": len(pts),
            "rules": {k: rule[k] for k in ("SUPERSEDE", "FLAG", "ADD_PROPOSED", "ADD_NEW", "ADD_EVIDENCE")},
            "llm_only": {k: llm[k] for k in ("SUPERSEDE", "FLAG", "ADD_NEW", "ADD_EVIDENCE")},
            "both_supersede": sum(1 for r in pts if r["relation"] == "supersedes" and base(r["decision"]) == "SUPERSEDE"),
            "llm_only_only_supersede": len(llm_only_sup),
            "llm_only_only_supersede_by_rule_decision": dict(Counter(f"{base(r['decision'])}:{r['reason']}"
                                                                     for r in llm_only_sup).most_common()),
            "rules_only_supersede (relation contradicts)": len(rule_only_sup)}


def strata(rows: list[dict]) -> dict[str, list[dict]]:
    pts = [r for r in rows if r["relation"] and r["candidate_id"]]
    return {"rule_supersede": [r for r in pts if base(r["decision"]) == "SUPERSEDE"],
            "rule_flag": [r for r in pts if base(r["decision"]) == "FLAG"],
            "llm_only_supersede": [r for r in pts if r["relation"] == "supersedes" and base(r["decision"]) != "SUPERSEDE"]}


def write_sheet(rows: list[dict]) -> dict:
    rc = next(r for r in yaml.safe_load(Path("configs/repos.yaml").read_text())["repos"] if r["id"] == "python-sdk")
    recs = {r["record_id"]: r for r in map(json.loads, Path(RUNS["python-sdk"]["frozen"], "5_reconciled_records.jsonl")
                                           .read_text().splitlines())}
    store = EventStore(Path("data/events/python-sdk.sqlite"))
    rnd = random.Random(0)
    st = strata(rows)
    picked = [(name, r) for name, n in (("rule_supersede", N_SUP), ("rule_flag", N_FLAG), ("llm_only_supersede", N_LLM))
              for r in rnd.sample(st[name], min(n, len(st[name])))]
    rnd.shuffle(picked)
    with SHEET.open("w", newline="") as f, KEY.open("w", newline="") as fk:
        w, wk = csv.writer(f), csv.writer(fk)
        w.writerow(["no", "event_id", "event_time", "event_title", "claim_entity", "claim_attribute", "claim_value",
                    "evidence_span", "old_record", "old_value", "old_valid_from", "old_evidence_event_ids",
                    f"relation_human ({LABELS})", "checker", "notes"])
        wk.writerow(["no", "stratum", "decision", "reason", "relation", "agreement", "event_id", "old_record",
                     "stratum_size"])
        for i, (name, r) in enumerate(picked, 1):
            c = json.loads(r["claim_json"]) if r["claim_json"] else {}
            old = recs.get(r["candidate_id"], {})
            e = store.get(r["event_id"], rc["fetched_at"])
            old_ev = [x for x in (old.get("evidence") or []) if (store.get(x, rc["fetched_at"]) or e).seq <= r["seq"]]
            w.writerow([i, r["event_id"], e.ts if e else "", (e.title if e else "") or "", c.get("entity"),
                        c.get("attribute"), c.get("value"), (c.get("evidence_span") or "")[:300], r["candidate_id"],
                        old.get("value"), old.get("valid_from"), " ".join(old_ev[:3]), "",
                        "QT" if i % 2 else "MZ", ""])
            wk.writerow([i, name, r["decision"], r["reason"], r["relation"], r["agreement"], r["event_id"],
                         r["candidate_id"], len(st[name])])
    return {"rows": len(picked), "by_stratum": dict(Counter(n for n, _ in picked)),
            "stratum_sizes": {k: len(v) for k, v in st.items()}, "sheet": str(SHEET), "key": str(KEY)}


def score() -> dict:
    key = {r["no"]: r for r in csv.DictReader(KEY.open())}
    lab = {}
    for r in csv.DictReader(SHEET.open()):
        v = next((v for k, v in r.items() if k.startswith("relation_human")), "").strip().lower()
        if v:
            lab[r["no"]] = v
    per = {}
    for name in ("rule_supersede", "rule_flag", "llm_only_supersede"):
        nos = [n for n, k in key.items() if k["stratum"] == name and n in lab and lab[n] != "unclear"]
        wrong = sum(lab[n] != "replaces" for n in nos)
        size = int(next((k["stratum_size"] for k in key.values() if k["stratum"] == name), 0))
        per[name] = {"labelled": len(nos), "not_replaces": wrong, "rate": wrong / len(nos) if nos else None,
                     "stratum_size": size}
    # rule-gated overwrites = rule_supersede; LLM-only overwrites = rule supersedes with relation "supersedes"
    # (approximated by the rule_supersede sample) + the LLM-only-only stratum, weighted by size.
    rs, ls = per["rule_supersede"], per["llm_only_supersede"]
    out = {"per_stratum": per, "incorrect_overwrite_rules": rs["rate"]}
    # LLM-only overwrites = rule supersedes whose label was "supersedes" (both systems) + the LLM-only-only stratum
    both = [n for n, k in key.items() if k["stratum"] == "rule_supersede" and k["relation"] == "supersedes"
            and n in lab and lab[n] != "unclear"]
    summ = json.loads((OUT / "summary.json").read_text())["python-sdk"]["counterfactual"]
    if both and ls["rate"] is not None:
        b_rate = sum(lab[n] != "replaces" for n in both) / len(both)
        nb, nl = summ["both_supersede"], summ["llm_only_only_supersede"]
        out["incorrect_overwrite_llm_only"] = (b_rate * nb + ls["rate"] * nl) / (nb + nl)
        out["llm_only_weights"] = {"both_supersede": nb, "llm_only_only": nl, "both_rate": b_rate}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--score", action="store_true")
    a = ap.parse_args(argv)
    OUT.mkdir(parents=True, exist_ok=True)
    if a.score:
        s = score()
        (OUT / "overwrite_scores.json").write_text(json.dumps(s, indent=1))
        print(json.dumps(s, indent=1))
        return 0
    summary = {}
    for repo, spec in RUNS.items():
        fr = audit(spec["frozen"], "5_reconciled")
        lo = audit(spec["llm_only"], "5A_reconciled_llm_only")
        summary[repo] = {"frozen_run": spec["frozen"], "replay": {"rules": counts(fr)},
                         "counterfactual": counterfactual(fr)}
        if lo is not None:
            summary[repo]["replay"]["llm_only"] = counts(lo)
            summary[repo]["replay"]["llm_only_run"] = spec["llm_only"]
            res = Path(spec["llm_only"]) / "summary.json"
            fres = Path(spec["frozen"]) / "summary.json"
            if res.exists() and fres.exists():
                acc = lambda p, k: next((v.get("accuracy") for n, v in json.loads(p.read_text()).items()
                                         if n.startswith(k) and isinstance(v, dict)), None)
                summary[repo]["replay"]["accuracy_auto"] = {"rules": acc(fres, "5_reconciled"),
                                                            "llm_only": acc(res, "5A_reconciled_llm_only")}
    if a.sheet:
        summary["python-sdk"]["sheet"] = write_sheet(audit(RUNS["python-sdk"]["frozen"], "5_reconciled"))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))
    lines = ["# H2 on real data: rule-gated vs LLM-only updates", "",
             "| repo | comparison | rules SUPERSEDE | rules FLAG | rules ADD_PROPOSED | LLM-only SUPERSEDE | LLM-only FLAG |",
             "|---|---|---|---|---|---|---|"]
    for repo, s in summary.items():
        r = s["replay"]
        if "llm_only" in r:
            lines.append(f"| {repo} | full replay | {r['rules']['SUPERSEDE']} | {r['rules']['FLAG']} | "
                         f"{r['rules']['ADD_PROPOSED']} | {r['llm_only']['SUPERSEDE']} | {r['llm_only']['FLAG']} |")
        c = s["counterfactual"]
        lines.append(f"| {repo} | counterfactual (same state) | {c['rules']['SUPERSEDE']} | {c['rules']['FLAG']} | "
                     f"{c['rules']['ADD_PROPOSED']} | {c['llm_only']['SUPERSEDE']} | {c['llm_only']['FLAG']} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if a.sheet:
        print(json.dumps(summary["python-sdk"]["sheet"], indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
