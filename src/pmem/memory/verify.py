"""Guardrail (ii): evidence verification (PROJECT_GUIDE.md §5 stage 4).

* code claim (span found in the diff): the whitespace-normalized span must be a substring of the event diff,
  and any file path the claim mentions must be in the event's ``files``.
* text claim: the span must be a substring of the title/body (case- and whitespace-insensitive), then an LLM
  entailment check ("does this text support this claim?").
A claim whose span is in neither is rejected.

``scope`` sets what the entailment check reads (config ``verify_scope``):
  * ``span``  - the quoted span only (the original strict check). On the litestar pilot it rejected 50 of 117
    claims as not_entailed, mostly claims that combine several points of one event while the span is one line.
  * ``event`` - (default) the whole event (title, body, diff; truncated to ``max_event_chars``), with the span
    marked as the quoted anchor. The verbatim-span check above is unchanged in both modes.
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
ENTAIL_SYSTEM_EVENT = ("Decide whether the event text supports the claim about the software project. The claim was "
                       "extracted from this event; the quoted span is where it was anchored, but the claim may also "
                       "rely on other parts of the same event. Answer supported=false if the event does not state "
                       "or clearly imply the claim. Answer only supported true/false.")
SCOPES = ("span", "event")
DEFAULT_MAX_EVENT_CHARS = 8000


def _ws(s: str) -> str:
    return " ".join(s.split())


def _diff_text(diff: str) -> str:
    # drop the +/- / space prefixes of patch lines so spans copied from code still match
    lines = [l[1:] if l[:1] in "+- " and not l.startswith(("+++", "---")) else l for l in diff.splitlines()]
    return "\n".join(lines)


def _event_text(e: Event, max_chars: int) -> str:
    text = e.text()
    return text if len(text) <= max_chars else text[:max_chars] + "\n[truncated]"


def entail_request(claim: Claim, e: Event, scope: str, max_event_chars: int = DEFAULT_MAX_EVENT_CHARS) -> tuple[str, str]:
    """(system, user) for the entailment check."""
    c = f"Claim: {claim.entity}.{claim.attribute} = {claim.value}"
    if scope == "span":
        return ENTAIL_SYSTEM, f"Text: \"{claim.evidence_span}\"\n\n{c}"
    if scope == "event":
        return ENTAIL_SYSTEM_EVENT, (f"Event {e.event_id} ({e.kind} by {e.actor}):\n<event>\n"
                                     f"{_event_text(e, max_event_chars)}\n</event>\n\n"
                                     f"Quoted span: \"{claim.evidence_span}\"\n\n{c}")
    raise ValueError(f"verify scope must be one of {SCOPES}, got {scope!r}")


def verify(claim: Claim, e: Event, client: LLMClient | None = None, *, use_llm: bool = True, scope: str = "event",
           max_event_chars: int = DEFAULT_MAX_EVENT_CHARS) -> tuple[bool, str]:
    if scope not in SCOPES:
        raise ValueError(f"verify scope must be one of {SCOPES}, got {scope!r}")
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
    system, user = entail_request(claim, e, scope, max_event_chars)
    r = client.complete([{"role": "user", "content": user}], system=system, json_schema=ENTAIL_SCHEMA, max_tokens=500,
                        tag="verify")
    ok = bool((r.parsed or {}).get("supported"))
    return ok, "text_entailed" if ok else "not_entailed"
