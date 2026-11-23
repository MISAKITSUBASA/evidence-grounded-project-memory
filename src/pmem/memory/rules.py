"""Step 4: rule-based decision (PROJECT_GUIDE.md §5 stage 4). Pure functions, no LLM."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Decision(str, Enum):
    ADD_NEW = "ADD_NEW"
    ADD_EVIDENCE = "ADD_EVIDENCE"
    SUPERSEDE = "SUPERSEDE"
    ADD_PROPOSED = "ADD_PROPOSED"
    FLAG = "FLAG"


@dataclass(frozen=True)
class NewEvidence:
    ts: str
    authority: int


@dataclass(frozen=True)
class OldRecord:
    valid_from: str
    authority: int


def decide(new: NewEvidence, old: OldRecord, relation: str, agreement: float, tau: float) -> tuple[Decision, str]:
    """Returns (decision, reason). ``reason`` names the failed conditions for FLAG / ADD_PROPOSED."""
    if relation == "unrelated":
        return Decision.ADD_NEW, "unrelated"
    if relation == "consistent":
        return Decision.ADD_EVIDENCE, "consistent"
    if relation not in ("contradicts", "supersedes"):
        raise ValueError(f"unknown relation {relation!r}")
    later = new.ts > old.valid_from
    authority_ok = new.authority >= old.authority
    confident = agreement >= tau
    merged = new.authority >= 2  # unmerged PRs / open issues / non-maintainer comments cannot supersede
    if later and authority_ok and confident and merged:
        return Decision.SUPERSEDE, "all_conditions_met"
    if not merged:
        return Decision.ADD_PROPOSED, "not_merged"
    failed = [name for name, ok in (("not_later", later), ("lower_authority", authority_ok),
                                     ("low_confidence", confident)) if not ok]
    return Decision.FLAG, ",".join(failed)


def decide_llm_only(relation: str) -> tuple[Decision, str]:
    """Ablation A: trust the LLM label alone."""
    if relation == "supersedes":
        return Decision.SUPERSEDE, "llm_supersedes"
    if relation == "consistent":
        return Decision.ADD_EVIDENCE, "consistent"
    if relation == "contradicts":
        return Decision.FLAG, "llm_contradicts"
    return Decision.ADD_NEW, "unrelated"
