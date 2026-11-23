"""Guardrail (ii): evidence verification (PROJECT_GUIDE.md §5 stage 4).

* code claim (span found in the diff): the whitespace-normalized span must be a substring of the event diff,
  and any file path the claim mentions must be in the event's ``files``.
* text claim: the span must be a substring of the title/body (case- and whitespace-insensitive), then an LLM
  entailment check ("does this text support this claim?").
A claim whose span is in neither is rejected.
"""

from __future__ import annotations

import re

from pmem.events.schema import Event
from pmem.llm import LLMClient

from .extract import Claim

PATH_RE = re.compile(r"[\w.-]+(?:/[\w.-]+)+\.\w+")
ENTAIL_SCHEMA = {"type": "object", "properties": {"supported": {"type": "boolean"}},
                 "required": ["supported"], "additionalProperties": False}
ENTAIL_SYSTEM = "Decide whether the quoted text supports the claim about the software project. Answer only supported true/false."


def _ws(s: str) -> str:
    return " ".join(s.split())


def _diff_text(diff: str) -> str:
    # drop the +/- / space prefixes of patch lines so spans copied from code still match
    lines = [l[1:] if l[:1] in "+- " and not l.startswith(("+++", "---")) else l for l in diff.splitlines()]
    return "\n".join(lines)


def verify(claim: Claim, e: Event, client: LLMClient | None = None, *, use_llm: bool = True) -> tuple[bool, str]:
    span = _ws(claim.evidence_span)
    if not span:
        return False, "empty_span"
    if e.diff and (span in _ws(e.diff) or span in _ws(_diff_text(e.diff))):
        mentioned = PATH_RE.findall(f"{claim.entity} {claim.value} {claim.evidence_span}")
        files = set(e.files or [])
        missing = [p for p in mentioned if not any(f.endswith(p) or p.endswith(f) for f in files)]
        if missing:
            return False, "file_not_in_event"
        return True, "code_span"
    text = _ws(f"{e.title or ''}\n{e.body or ''}").lower()
    if span.lower() not in text:
        return False, "span_not_found"
    if not use_llm or client is None:
        return True, "text_span"
    r = client.complete(
        [{"role": "user", "content": f"Text: \"{claim.evidence_span}\"\n\nClaim: {claim.entity}.{claim.attribute} = {claim.value}"}],
        system=ENTAIL_SYSTEM, json_schema=ENTAIL_SCHEMA, max_tokens=500, tag="verify")
    ok = bool((r.parsed or {}).get("supported"))
    return ok, "text_entailed" if ok else "not_entailed"
