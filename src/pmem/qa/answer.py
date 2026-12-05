"""Unified answering entry point: same model, same prompt, temperature 0 for every configuration.
Only ``ContextBundle.text`` differs (PROJECT_GUIDE.md §5 stage 3)."""

from __future__ import annotations

from pmem.baselines.base import ContextBundle
from pmem.llm import LLMClient, Result

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "evidence_event_ids": {"type": "array", "items": {"type": "string"}},
        "unknown": {"type": "boolean"},
    },
    "required": ["answer", "evidence_event_ids", "unknown"],
    "additionalProperties": False,
}

SYSTEM = """You answer questions about the current state of a software project as of a given time, using only \
the provided project memory. Give a short answer (a phrase or one sentence). Cite the event_ids that support it. \
If the memory does not contain the answer, set "unknown" to true and answer "unknown"."""


def answer(client: LLMClient, repo: str, question: str, as_of: str, ctx: ContextBundle, *, tag: str = "answer",
           seed: int = 0) -> Result:
    user = (
        f"Repository: {repo}\nAs of: {as_of}\n\n<memory>\n{ctx.text or '(empty)'}\n</memory>\n\n"
        f"Question: {question}"
    )
    return client.complete(
        [{"role": "user", "content": user}], system=SYSTEM, json_schema=ANSWER_SCHEMA, temperature=0.0,
        max_tokens=1500, tag=tag, seed=seed,
    )
