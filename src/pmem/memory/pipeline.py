"""Configuration (5): evidence-grounded reconciliation (PROJECT_GUIDE.md §5 stage 4).

Per event: PR lifecycle (guardrail iv) -> extract (shared stream) -> verify (guardrail ii) -> candidates ->
relate (n samples) -> rules -> apply. Every decision is written to audit_log.

Ablation switches: ``rule_mode`` ("rules" | "llm_only", ablation A), ``verify_evidence`` (ablation B),
``tau`` and ``n_samples`` (ablation C), ``verify_scope`` ("event" | "span", what the entailment check reads) and
``lookup`` (guardrail i: deterministic git/PR metadata facts for attribution and status questions; ``None`` is the
"5_reconciled_nolookup" ablation).
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from pmem.baselines.base import RECORDS_HEADER, ContextBundle, est_tokens
from pmem.events.schema import Event
from pmem.llm import LLMClient

from .candidates import candidates
from .extract import Claim
from .lookup import MetadataLookup
from .relate import relate
from .retrieve import rank
from .rules import Decision, NewEvidence, OldRecord, decide, decide_llm_only
from .schema import Record
from .store import MemoryStore
from .stream import ClaimStream
from .verify import verify

PRIORITY = {"supersedes": 0, "contradicts": 1, "consistent": 2, "unrelated": 3}


def pr_of(e: Event) -> str | None:
    if e.kind in ("pr_opened", "pr_merged", "pr_closed", "pr_review"):
        return e.source_id
    if e.parent_id and e.parent_id.startswith("pr:"):
        return e.parent_id.split(":")[1]
    return None


@dataclass
class Pending:
    old_id: str
    relation: str
    agreement: float


def shown_ev(r: Record) -> list[str]:
    """Evidence ids printed for a record: the first (where it came from) and the two newest (why it holds now, e.g.
    the merge that made a proposal active). Showing only the oldest three hid the merge of long-lived records."""
    ev = r.evidence
    return ev if len(ev) <= 3 else [ev[0], *ev[-2:]]


class ReconciledMemory:
    name = "5_reconciled"

    def __init__(self, client: LLMClient, stream: ClaimStream | None = None, *, embed_fn=None, tau: float = 2 / 3,
                 n_samples: int = 3, rule_mode: str = "rules", verify_evidence: bool = True, budget_tokens: int = 2000,
                 store: MemoryStore | None = None, repo: str = "", verify_scope: str = "event",
                 lookup: MetadataLookup | None = None, name: str | None = None, workers: int = 1,
                 candidate_cap: int | None = None):
        self.client = client
        self.stream = stream or ClaimStream(client)
        self.embed_fn, self.tau, self.n, self.rule_mode = embed_fn, tau, n_samples, rule_mode
        self.verify_evidence, self.budget, self.repo = verify_evidence, budget_tokens, repo
        self.verify_scope, self.lookup = verify_scope, lookup
        self.candidate_cap = candidate_cap
        self.cap_stats = {"claims_with_candidates": 0, "claims_capped": 0}
        # workers > 1: verification of an event's claims and relate calls of one claim run concurrently. The
        # order of reconciliation (and so every decision) is the same as with workers=1.
        self.pool = ThreadPoolExecutor(workers) if workers > 1 else None
        self.sample_pool = ThreadPoolExecutor(workers * 3) if workers > 1 else None
        if name:
            self.name = name
        self.store = store or MemoryStore()
        self.pending: dict[str, Pending] = {}  # proposed record -> the active record it would replace
        self.cost = 0.0

    # ------------------------------------------------------------------ ingest
    def ingest(self, e: Event) -> None:
        if self.lookup is not None:
            self.lookup.ingest(e)
        self._pr_lifecycle(e)
        claims = self.stream.claims(e)
        if self.verify_evidence and self.pool is not None and len(claims) > 1:
            verdicts = list(self.pool.map(lambda c: verify(c, e, self.client, scope=self.verify_scope), claims))
        else:
            verdicts = [None] * len(claims)
        for c, v in zip(claims, verdicts):
            self._reconcile(c, e, v)

    def _pr_lifecycle(self, e: Event) -> None:
        if e.kind == "pr_merged":
            for r in self.store.proposed_from_pr(e.source_id):
                self.store.set_status(r.record_id, "active", e.ts, e.seq, reason="pr_merged")
                self.store.set_authority(r.record_id, max(r.authority, e.authority))
                self.store.audit(e.seq, e.event_id, None, r.record_id, None, None, "PROMOTE", "pr_merged")
                p = self.pending.pop(r.record_id, None)
                if p:
                    old = self.store.get(p.old_id)
                    if old.status in ("active", "proposed"):
                        self._apply_conflict(self.store.get(r.record_id), old, e, p.relation, p.agreement)
        elif e.kind == "pr_closed":
            for r in self.store.proposed_from_pr(e.source_id):
                self.store.set_status(r.record_id, "superseded", e.ts, e.seq, reason="pr_closed", valid_to=e.ts)
                self.store.add_evidence(r.record_id, e.event_id, "", True, r.authority)  # the close is evidence too
                self.store.audit(e.seq, e.event_id, None, r.record_id, None, None, "CLOSE_PROPOSED", "pr_closed")
                self.pending.pop(r.record_id, None)

    def _apply_conflict(self, new: Record, old: Record, e: Event, relation: str, agreement: float) -> None:
        """Re-run the rules for a promoted record against the record it would replace."""
        d, reason = decide(NewEvidence(e.ts, e.authority), OldRecord(old.valid_from, old.authority), relation,
                           agreement, self.tau) if self.rule_mode == "rules" else decide_llm_only(relation)
        if d == Decision.SUPERSEDE:
            self.store.set_status(old.record_id, "superseded", e.ts, e.seq, valid_to=e.ts, superseded_by=new.record_id)
        elif d == Decision.FLAG:
            self.store.set_status(new.record_id, "flagged", e.ts, e.seq, reason=reason)
        self.store.audit(e.seq, e.event_id, None, old.record_id, relation, agreement, f"PROMOTED_{d.value}", reason)

    def _new_record(self, c: Claim, e: Event, status: str, conf: float, reason: str | None) -> Record:
        r = Record(record_id=self.store.new_id(), repo=self.repo, rtype=c.rtype, entity=c.entity,
                   attribute=c.attribute, value=c.value, status=status, confidence=conf, authority=e.authority,
                   valid_from=e.ts, created_seq=e.seq, created_ts=e.ts, source_pr=pr_of(e) if e.kind == "pr_opened" else None,
                   status_reason=reason)
        return self.store.add(r, e.event_id, c.evidence_span, True, e.seq)

    def _reconcile(self, c: Claim, e: Event, verdict: tuple[bool, str] | None = None) -> None:
        cj = c.model_dump()
        if self.verify_evidence:
            ok, why = verdict or verify(c, e, self.client, scope=self.verify_scope)
            if not ok:
                self.store.audit(e.seq, e.event_id, cj, None, None, None, "REJECT", why)
                return
        cst: dict = {}
        cands = candidates(self.store, c, self.embed_fn, cap=self.candidate_cap, stats=cst)
        if cands:
            self.cap_stats["claims_with_candidates"] += 1
            self.cap_stats["claims_capped"] += int(cst.get("capped", False))
        base_status = "active" if e.authority >= 2 else "proposed"
        if not cands:
            r = self._new_record(c, e, base_status, 1.0, None)
            self.store.audit(e.seq, e.event_id, cj, None, None, None, "ADD_NEW", "no_candidates")
            return
        scored = []
        if self.pool is not None:
            results = list(self.pool.map(lambda rec: relate(self.client, c, e, rec, n=self.n, pool=self.sample_pool),
                                         cands))
        else:
            results = [relate(self.client, c, e, rec, n=self.n) for rec in cands]
        for rec, (lab, agr, _) in zip(cands, results):
            scored.append((PRIORITY[lab], -agr, rec.created_seq, lab, agr, rec))
        scored.sort(key=lambda t: t[:3])
        _, _, _, lab, agr, old = scored[0]
        if self.rule_mode == "rules":
            d, reason = decide(NewEvidence(e.ts, e.authority), OldRecord(old.valid_from, old.authority), lab, agr, self.tau)
        else:
            d, reason = decide_llm_only(lab)
        self.store.audit(e.seq, e.event_id, cj, old.record_id, lab, agr, d.value, reason)
        if d == Decision.ADD_NEW:
            self._new_record(c, e, base_status, agr, None)
        elif d == Decision.ADD_EVIDENCE:
            self.store.add_evidence(old.record_id, e.event_id, c.evidence_span, True, e.authority)
        elif d == Decision.SUPERSEDE:
            new = self._new_record(c, e, "active", agr, None)
            self.store.set_status(old.record_id, "superseded", e.ts, e.seq, valid_to=e.ts, superseded_by=new.record_id)
        elif d == Decision.ADD_PROPOSED:
            new = self._new_record(c, e, "proposed", agr, reason)
            self.pending[new.record_id] = Pending(old.record_id, lab, agr)
        elif d == Decision.FLAG:
            self._new_record(c, e, "flagged", agr, reason)

    # ------------------------------------------------------------------ query

    def context_for(self, question: str, as_of: str) -> ContextBundle:
        vis = self.store.as_of(as_of)
        latest_sup: dict[tuple[str, str], tuple[Record, str]] = {}
        items, recs, shown = [], [], []  # shown: the event ids printed for each item
        for r, st in vis:
            if st == "superseded":
                if r.superseded_by is None:  # closed proposal (PR closed unmerged): never became project state, but
                    if r.valid_to is not None and r.valid_to <= as_of:  # the rejection itself is a fact to keep
                        items.append((f"{r.entity} {r.attribute} {r.value}",
                                      f"- [events: {', '.join(r.evidence[-3:])}] [REJECTED PROPOSAL: PR #{r.source_pr} "
                                      f"closed without merging at {r.valid_to}] {r.entity} / {r.attribute} was "
                                      f"proposed as: {r.value} (proposed {r.valid_from})"))
                        recs.append(r)
                        shown.append(r.evidence[-3:])
                    continue
                latest_sup[(r.entity, r.attribute)] = (r, st)  # keeps the most recent one (ordered by created_seq)
                continue
            tag = {"active": "", "proposed": "[PROPOSED, not merged] ", "flagged": "[UNRESOLVED CONFLICT] "}.get(st, "")
            items.append((f"{r.entity} {r.attribute} {r.value}",
                          f"- [events: {', '.join(shown_ev(r))}] {tag}{r.entity} / {r.attribute}: {r.value} "
                          f"({r.rtype}; since {r.valid_from})"))
            recs.append(r)
            shown.append(shown_ev(r))
        for (ent, att), (r, _) in latest_sup.items():
            if r.valid_to is not None and r.valid_to > as_of:
                continue
            items.append((f"{r.entity} {r.attribute} {r.value}",
                          f"- [events: {', '.join(shown_ev(r))}] [SUPERSEDED at {r.valid_to}] {r.entity} / "
                          f"{r.attribute} was: {r.value} (valid {r.valid_from} to {r.valid_to})"))
            recs.append(r)
            shown.append(shown_ev(r))
        idx = rank(question, items, self.budget, self.embed_fn)
        text = "\n".join(items[i][1] for i in idx)
        if text:
            text = f"{RECORDS_HEADER}\n{text}"
        ids = list(dict.fromkeys(eid for i in idx for eid in shown[i]))
        if self.lookup is not None:  # guardrail (i): facts from the event stream, never from extracted records
            facts, fact_ids = self.lookup.render(question, as_of)
            if facts:
                text = f"{facts}\n\n{text}" if text else facts
                ids = list(dict.fromkeys(fact_ids + ids))
        return ContextBundle(text, ids, est_tokens(text))


def make_full_system(client: LLMClient, cfg: dict, embed_fn, *, use_lookup: bool = True, name_status=None,
                     name: str | None = None, workers: int = 1) -> ReconciledMemory:
    return ReconciledMemory(client, embed_fn=embed_fn, tau=cfg.get("tau", 2 / 3), budget_tokens=cfg["context_budget_tokens"],
                            verify_scope=cfg.get("verify_scope", "event"),
                            lookup=MetadataLookup(name_status) if use_lookup else None, name=name, workers=workers,
                            candidate_cap=cfg.get("relate_candidate_cap"))
