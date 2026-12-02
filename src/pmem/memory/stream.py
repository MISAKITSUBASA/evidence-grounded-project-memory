"""Shared claim-extraction stream for configurations (4) and (5).

Both configurations feed the same events in the same order through this class, so the extraction prompts
(including the existing-entity-key list) are byte-identical and the LLM disk cache is shared: any difference
between (4) and (5) comes only from reconciliation. The key list therefore contains every extracted entity,
whether or not (5) later accepts the claim.
"""

from __future__ import annotations

from pmem.events.schema import Event
from pmem.llm import LLMClient

from .extract import MAX_KEYS, Claim, extract


class ClaimStream:
    def __init__(self, client: LLMClient, key_cap: int | None = None):
        self.client = client
        self.key_cap = key_cap or int(client.cfg.get("extract_key_cap", MAX_KEYS))
        self.capped_events = 0  # events whose prompt listed only key_cap of the existing keys
        self.keys: list[str] = []
        self.cost = 0.0  # newly billed (cache misses only)
        self.input_tokens = 0  # including cache hits, for cost-per-config reporting
        self.output_tokens = 0
        self.rejected = 0

    def claims(self, e: Event) -> list[Claim]:
        if len(self.keys) > self.key_cap:
            self.capped_events += 1
        cs, info = extract(self.client, e, self.keys, max_keys=self.key_cap)
        self.cost += info["cost_usd"]
        self.input_tokens += info["input_tokens"]
        self.output_tokens += info["output_tokens"]
        self.rejected += int(info["rejected"])
        for c in cs:
            if c.entity not in self.keys:
                self.keys.append(c.entity)
        return cs
