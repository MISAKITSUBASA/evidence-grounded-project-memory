#!/usr/bin/env python
"""Agreement between the human scores and the automatic judge on the blinded scoring sheets. No LLM calls.

    python scripts/human_agreement.py        # -> results/human_scoring/agreement.{json,md}

Reads data/pilot/<repo>/human_scoring.csv (filled) and its _KEY.csv. The automatic label is correct / incorrect /
stale / abstain; a human "incorrect" whose note says "stale" counts as stale. The human sheet also allows "partially", which is mapped to incorrect (strict) and to
correct (lenient), and both are reported. Agreement and Cohen's kappa are given overall, per repository, per checker,
and per judge method (llm, string, unknown_flag); the LLM-judged rows are the ones the check is really about.
"""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

REPOS = ("litestar", "python-sdk")
SCORE = "score(correct/partially/incorrect/abstain)"
LABELS = ("correct", "incorrect", "abstain")  # the judge also has "stale"; a human "incorrect" noted "stale" is stale
OUT = Path("results/human_scoring")


def kappa(pairs: list[tuple[str, str]]) -> float | None:
    n = len(pairs)
    if not n:
        return None
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[l] * cb[l] for l in set(ca) | set(cb)) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def stats(rows: list[dict], mode: str) -> dict:
    m = {"partially": "incorrect" if mode == "strict" else "correct"}
    pairs = [(m.get(r["human"], r["human"]), r["judge"]) for r in rows]
    n = len(pairs)
    agree = sum(a == b for a, b in pairs)
    return {"n": n, "agree": agree, "agreement": agree / n if n else None, "kappa": kappa(pairs),
            "human_correct": sum(a == "correct" for a, _ in pairs), "judge_correct": sum(b == "correct" for _, b in pairs),
            "confusion(human->judge)": {f"{a}->{b}": c for (a, b), c in sorted(Counter(pairs).items())}}


def main() -> int:
    rows = []
    for repo in REPOS:
        d = Path(f"data/pilot/{repo}")
        key = {r["row"]: r for r in csv.DictReader((d / "human_scoring_KEY.csv").open())}
        for r in csv.DictReader((d / "human_scoring.csv").open(encoding="utf-8-sig")):
            k = key[r["row"]]
            assert k["qid"] == r["qid"] and k["system"] == r["system"], (repo, r["row"])
            h = r[SCORE].strip().lower()
            assert h in LABELS + ("partially",), (repo, r["row"], h)
            if h == "incorrect" and "stale" in r["notes"].lower():
                h = "stale"
            rows.append({"repo": repo, "row": r["row"], "qid": r["qid"], "checker": r["checker"],
                         "config": k["configuration"], "method": k["judge_method"], "judge": k["llm_judge_label"],
                         "human": h, "notes": r["notes"].strip()})
    groups = {"all": rows}
    for field in ("repo", "checker", "method"):
        for v in sorted({r[field] for r in rows}):
            groups[f"{field}={v}"] = [r for r in rows if r[field] == v]
    out = {g: {mode: stats(rs, mode) for mode in ("strict", "lenient")} for g, rs in groups.items()}
    disagree = [r for r in rows if {"partially": "incorrect"}.get(r["human"], r["human"]) != r["judge"]]
    out["disagreements"] = disagree
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "agreement.json").write_text(json.dumps(out, indent=1))

    lines = ["# Human scoring vs automatic judge", "",
             "200 blinded answers (100 per repository, 50 per checker per repository). `partially` counts as incorrect "
             "(strict) or correct (lenient).", "",
             "| group | n | agreement strict | kappa strict | agreement lenient | kappa lenient | human correct | judge correct |",
             "|---|---|---|---|---|---|---|---|"]
    f = lambda x: "–" if x is None else f"{x:.3f}"
    for g in groups:
        s, l = out[g]["strict"], out[g]["lenient"]
        lines.append(f"| {g} | {s['n']} | {f(s['agreement'])} | {f(s['kappa'])} | {f(l['agreement'])} | {f(l['kappa'])} "
                     f"| {s['human_correct']}–{l['human_correct']} | {s['judge_correct']} |")
    lines += ["", f"## Disagreements (strict), {len(disagree)}", "", "| repo | row | qid | config | method | judge | human | notes |",
              "|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r['repo']} | {r['row']} | {r['qid']} | {r['config']} | {r['method']} | {r['judge']} | {r['human']} | {r['notes']} |"
              for r in disagree]
    (OUT / "agreement.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
