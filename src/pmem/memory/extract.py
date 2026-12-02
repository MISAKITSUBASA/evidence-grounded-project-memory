"""Step 1: claim extraction (PROJECT_GUIDE.md §5 stage 4, step 1) - pilot prototype.

No verification, candidate retrieval or reconciliation yet; this is used in the pilot to measure cost
per event and entity-key consistency.
"""

from __future__ import annotations

import re

from pydantic import BaseModel, Field, ValidationError

from pmem.events.schema import Event
from pmem.llm import LLMClient


class Claim(BaseModel):
    rtype: str = Field(pattern="^(decision|requirement|impl_status)$")
    entity: str
    attribute: str
    value: str
    evidence_span: str


CLAIMS_SCHEMA = {
    "type": "object",
    "properties": {
        "claims": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "rtype": {"type": "string", "enum": ["decision", "requirement", "impl_status"]},
                    "entity": {"type": "string"},
                    "attribute": {"type": "string"},
                    "value": {"type": "string"},
                    "evidence_span": {"type": "string"},
                },
                "required": ["rtype", "entity", "attribute", "value", "evidence_span"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["claims"],
    "additionalProperties": False,
}

SYSTEM = """You maintain a structured memory of a software project's state. From ONE repository event, extract \
claims about the project's state that a new engineer joining the project would need to know.

Claim types:
- decision: a technical choice the project made or proposed (library, design, API shape, policy, supported versions).
- requirement: something the project must or must not do (constraint, compatibility promise, deprecation, rule).
- impl_status: the implementation state of a feature, fix, or component (added, removed, fixed, broken, in progress).

Fields:
- entity: a short, normalized, lowercase dotted key for the thing the claim is about, e.g. "python_support", \
"dto.msgspec_backend", "openapi.schema_generation", "docs.build". REUSE a key from the existing-keys list whenever \
the event is about the same thing, even if it is phrased differently; create a new key only for a new thing.
- attribute: what aspect of the entity, e.g. "choice", "status", "min_version", "default", "policy".
- value: the stated value, short.
- evidence_span: an exact, verbatim substring copied from the event text or diff that supports the claim.

Rules:
- Return {"claims": []} when the event carries no lasting project-state information (thanks, +1, LGTM, CI noise, \
questions without an answer, purely personal comments). Most comments should yield no claims.
- Do not record who did something; actors are tracked separately.
- At most 5 claims per event; prefer the most important ones."""


def render_event(e: Event, max_chars: int = 12000) -> str:
    head = f"event_id: {e.event_id}\nkind: {e.kind}\ntime: {e.ts}\nparent: {e.parent_id or '-'}"
    body = f"title: {e.title or ''}\n\nbody:\n{e.body or ''}"
    if e.diff:
        body += f"\n\nfiles: {', '.join(e.files or [])}\n\ndiff:\n{e.diff}"
    if len(body) > max_chars:
        body = body[:max_chars] + "\n[truncated for extraction]"
    return head + "\n" + body


# Cap on the existing-key list in the prompt (config ``extract_key_cap``). The full list grows to thousands of keys
# on a 3,500-event window. Below the cap every key is listed (the litestar pilot never reached it: 22 keys).
MAX_KEYS = 200
_TOK = re.compile(r"[a-z0-9]+")


def select_keys(existing_keys: list[str], e: Event, max_keys: int = MAX_KEYS) -> list[str]:
    """All keys if there are at most ``max_keys``; otherwise the keys sharing the most word tokens with the event
    (title, body, file paths), ties broken by recency, filled up with the most recent keys. Deterministic."""
    if len(existing_keys) <= max_keys:
        return list(existing_keys)
    text = set(_TOK.findall(" ".join([e.title or "", e.body or "", " ".join(e.files or [])]).lower()))
    order = {k: i for i, k in enumerate(existing_keys)}  # later = more recent
    scored = [(len(set(_TOK.findall(k.lower())) & text), order[k], k) for k in existing_keys]
    hits = [k for s, _, k in sorted(scored, key=lambda t: (-t[0], -t[1])) if s > 0][:max_keys]
    rest = [k for k in reversed(existing_keys) if k not in set(hits)][: max_keys - len(hits)]
    return hits + rest


def build_messages(e: Event, existing_keys: list[str], max_keys: int = MAX_KEYS) -> list[dict]:
    existing_keys = select_keys(existing_keys, e, max_keys)
    keys = ", ".join(sorted(existing_keys)) if existing_keys else "(none yet)"
    return [{"role": "user", "content": f"Existing entity keys: {keys}\n\n<event>\n{render_event(e)}\n</event>"}]


def extract(client: LLMClient, e: Event, existing_keys: list[str], *, tag: str = "extract",
            max_keys: int = MAX_KEYS) -> tuple[list[Claim], dict]:
    """Returns (claims, info). Invalid output is retried once, then rejected (guardrail iii)."""
    msgs = build_messages(e, existing_keys, max_keys)
    info = {"event_id": e.event_id, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0, "cached": True,
            "rejected": False}
    for attempt in range(2):
        r = client.complete(msgs, system=SYSTEM, json_schema=CLAIMS_SCHEMA, max_tokens=4000, tag=tag, seed=attempt)
        info["input_tokens"] += r.input_tokens
        info["output_tokens"] += r.output_tokens
        info["cost_usd"] += 0.0 if r.cached else r.cost_usd
        info["cached"] = info["cached"] and r.cached
        try:
            return [Claim(**c) for c in (r.parsed or {})["claims"]], info
        except (KeyError, TypeError, ValidationError):
            continue
    info["rejected"] = True
    return [], info
