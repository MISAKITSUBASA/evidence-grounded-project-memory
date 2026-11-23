"""Shared claim-extraction stream for configurations (4) and (5).

Both configurations feed the same events in the same order through this class, so the extraction prompts
(including the existing-entity-key list) are byte-identical and the LLM disk cache is shared: any difference
between (4) and (5) comes only from reconciliation. The key list therefore contains every extracted entity,
whether or not (5) later accepts the claim.
"""

from __future__ import annotations

from pmem.events.schema import Event
from pmem.llm import LLMClient

from .extract import Claim, extract


class ClaimStream:
    def __init__(self, client: LLMClient):
        self.client = client
        self.keys: list[str] = []
        self.cost = 0.0  # newly billed (cache misses only)
        self.input_tokens = 0  # including cache hits, for cost-per-config reporting
        self.output_tokens = 0
        self.rejected = 0

    def claims(self, e: Event) -> list[Claim]:
        cs, info = extract(self.client, e, self.keys)
        self.cost += info["cost_usd"]
        self.input_tokens += info["input_tokens"]
        self.output_tokens += info["output_tokens"]
        self.rejected += int(info["rejected"])
        for c in cs:
            if c.entity not in self.keys:
                self.keys.append(c.entity)
        return cs
