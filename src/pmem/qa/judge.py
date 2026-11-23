"""Answer grading (PROJECT_GUIDE.md §5 stage 3): correct / stale / incorrect / abstain.

Factual (auto-labelled) questions are first graded by normalized string matching; anything ambiguous or
unmatched, and every decision question, goes to the LLM judge. The judge only sees the ``answer`` field.
"""

from __future__ import annotations

import re

from pmem.llm import LLMClient

from .questions import Question

LABELS = ["correct", "stale", "incorrect", "abstain"]
JUDGE_SCHEMA = {
    "type": "object",
    "properties": {"label": {"type": "string", "enum": LABELS}},
    "required": ["label"],
    "additionalProperties": False,
}
SYSTEM = """You grade answers about a software project's state at a point in time.
Labels:
- correct: the answer states the gold answer (or an acceptable equivalent) as the current state.
- stale: the answer states one of the previous answers (true earlier, no longer true) as the current state.
- incorrect: anything else that commits to an answer.
- abstain: the answer says it does not know / cannot tell.
Judge meaning, not wording. Extra detail is fine if the stated current value is right. Output only the label."""


def norm(s: str) -> str:
    s = s.lower().replace("`", "").replace('"', "").replace("'", "")
    s = re.sub(r"[^a-z0-9_.@/<>+-]+", " ", s)
    return " ".join(s.split())


def _contains(pred: str, gold: str) -> bool:
    p, g = norm(pred), norm(gold)
    if not g:
        return False
    return p == g or re.search(rf"(?<![a-z0-9_]){re.escape(g)}(?![a-z0-9_])", p) is not None


def string_grade(q: Question, pred: str) -> str | None:
    """Return a label, or None if string matching cannot decide."""
    gold_hit = any(_contains(pred, g) for g in [q.answer, *q.acceptable])
    prev_hit = any(_contains(pred, p.value) for p in q.previous_answers if norm(p.value) != norm(q.answer))
    # "closed without merging" contains "closed"; "reopened" must not match "open": handled by word boundaries.
    if gold_hit and not prev_hit:
        return "correct"
    if prev_hit and not gold_hit:
        return "stale"
    return None


def grade(client: LLMClient | None, q: Question, parsed: dict | None) -> tuple[str, str]:
    """Returns (label, method) where method is 'unknown_flag' | 'string' | 'llm' | 'no_judge'."""
    if not parsed:
        return "incorrect", "unparsable"
    pred = str(parsed.get("answer", ""))
    if norm(pred) in ("unknown", "i dont know", "not known", "") or (
            parsed.get("unknown") and len(norm(pred).split()) <= 3 and "unknown" in norm(pred)):
        return "abstain", "unknown_flag"
    # a substantive answer is graded even if the model also set unknown=true
    if q.category != "decision":
        lab = string_grade(q, pred)
        if lab is not None:
            return lab, "string"
    if client is None:
        return "incorrect", "no_judge"
    prev = "; ".join(f"{p.value} (until {p.valid_until})" for p in q.previous_answers) or "(none)"
    user = (f"Question: {q.question}\nGold answer (current as of {q.checkpoint}): {q.answer}\n"
            f"Acceptable equivalents: {', '.join(q.acceptable) or '(none)'}\nPrevious answers: {prev}\n\n"
            f"Answer to grade: {pred}")
    r = client.complete([{"role": "user", "content": user}], system=SYSTEM, json_schema=JUDGE_SCHEMA,
                        max_tokens=1000, tag="judge")
    lab = (r.parsed or {}).get("label")
    return (lab if lab in LABELS else "incorrect"), "llm"
