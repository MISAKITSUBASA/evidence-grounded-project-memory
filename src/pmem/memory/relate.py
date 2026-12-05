"""Step 3: relation classification with n samples and majority vote (PROJECT_GUIDE.md §5 stage 4).

confidence (agreement) = share of the majority label. If no label has a majority of 2+ (all different), the
label is 'unrelated' with agreement 1/n.

Note: claude-haiku-5-5 rejects a non-default temperature, so the requested temperature (0.7) is not sent;
samples differ only through the model's own nondeterminism. ``seed`` keeps them as separate cache entries.
"""

from __future__ import annotations

from collections import Counter

from pmem.events.schema import Event
from pmem.llm import LLMClient

from .extract import Claim
from .schema import Record

RELATIONS = ["consistent", "contradicts", "supersedes", "unrelated"]
SCHEMA = {"type": "object", "properties": {"relation": {"type": "string", "enum": RELATIONS}},
          "required": ["relation"], "additionalProperties": False}
SYSTEM = """You compare a new claim about a software project with an existing memory record.
Answer with one relation:
- consistent: the claim says the same thing as the record, or adds compatible detail.
- supersedes: the claim reports that the record's value has CHANGED (replaced, reverted, migrated, removed, \
renamed, decided differently) and the claim's value is now the current one.
- contradicts: the claim and the record cannot both be true, but the claim does not clearly report a change \
(e.g. a disagreement or a conflicting statement).
- unrelated: they are about different things (different entity or a different aspect)."""


def render(claim: Claim, event: Event, rec: Record) -> str:
    return (f"Existing record ({rec.status}, since {rec.valid_from}, authority {rec.authority}):\n"
            f"  {rec.entity}.{rec.attribute} = {rec.value}  [{rec.rtype}]\n\n"
            f"New claim from {event.kind} {event.event_id} at {event.ts} (authority {event.authority}):\n"
            f"  {claim.entity}.{claim.attribute} = {claim.value}  [{claim.rtype}]\n"
            f"  evidence: \"{claim.evidence_span[:600]}\"\n"
            f"  event title: {event.title or ''}")


def relate(client: LLMClient, claim: Claim, event: Event, rec: Record, n: int = 3,
           temperature: float = 0.7, pool=None, model: str | None = None,
           effort: str | None = None) -> tuple[str, float, list[str]]:
    """``pool`` (a concurrent.futures executor) runs the n samples concurrently; results are identical."""
    msgs = [{"role": "user", "content": render(claim, event, rec)}]

    def one(s: int) -> str:
        r = client.complete(msgs, system=SYSTEM, json_schema=SCHEMA, temperature=temperature, seed=s,
                            max_tokens=1000 if effort in (None, "low") else 8000, tag="relate", model=model,
                            effort=effort)
        lab = (r.parsed or {}).get("relation")
        return lab if lab in RELATIONS else "unrelated"

    labels = list(pool.map(one, range(n))) if pool is not None else [one(s) for s in range(n)]
    top, cnt = Counter(labels).most_common(1)[0]
    if cnt == 1 and n > 1:
        return "unrelated", 1 / n, labels
    return top, cnt / n, labels
