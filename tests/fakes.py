"""Fake LLM backend for tests: deterministic responses keyed on the system prompt."""

import json
import re

from pmem.llm import BackendResponse, LLMClient

FACT = re.compile(r"FACT (\w+)=(\w+)")


class FakeBackend:
    """- extraction: one claim per 'FACT k=v' in the event
       - summary: keeps every 'FACT k=v' seen in summary + new events
       - answer: echoes the memory text
       - judge: 'incorrect'"""

    def __init__(self):
        self.calls = []

    def call(self, *, model, system, messages, max_tokens, temperature, json_schema, effort):
        content = messages[-1]["content"]
        self.calls.append((system[:40] if system else "", content))
        if system and system.startswith("You maintain a structured memory"):
            event = content.split("<event>", 1)[1]
            claims = [{"rtype": "decision", "entity": k, "attribute": "choice", "value": v,
                       "evidence_span": f"FACT {k}={v}"} for k, v in FACT.findall(event)]
            return BackendResponse(json.dumps({"claims": claims}), 100, 20, "end_turn")
        if system and system.startswith("You maintain a running summary"):
            facts = sorted(set(f"FACT {k}={v}" for k, v in FACT.findall(content)))
            return BackendResponse(" ".join(facts), 100, 20, "end_turn")
        if json_schema and "label" in json_schema.get("properties", {}):
            return BackendResponse(json.dumps({"label": "incorrect"}), 50, 5, "end_turn")
        if json_schema and "answer" in json_schema.get("properties", {}):
            mem = content.split("<memory>", 1)[1].split("</memory>", 1)[0]
            return BackendResponse(json.dumps({"answer": mem.strip()[:200], "evidence_event_ids": [], "unknown": False}),
                                   100, 20, "end_turn")
        return BackendResponse(json.dumps({}), 10, 5, "end_turn")


CFG = {"llm": {"model": "m", "budget_usd": 100.0, "budget_scope": "t", "no_sampling_params": ["m"]},
       "pricing": {"m": {"input": 1.0, "output": 2.0}}}


def fake_client():
    return LLMClient(CFG, backend=FakeBackend(), db_path=":memory:")
