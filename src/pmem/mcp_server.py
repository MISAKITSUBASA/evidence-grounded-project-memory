"""Read-only MCP server over a project's reconciled memory and its event store (PROJECT_GUIDE.md stage 7).

Tools (stdio transport, nothing is written):
  get_project_state(topic, as_of?)    current (active) records about a topic, plus open proposals/conflicts, with evidence
  get_history(entity, as_of?)         every record of an entity over time, incl. superseded/rejected, with the decisions
  who_changed(path_or_entity, as_of?) deterministic attribution from the event store (never from LLM output)
  get_evidence(event_id)              the raw event: text and a diff excerpt
  list_conflicts(as_of?)              flagged records (unresolved conflicts) with the rule that failed

``as_of`` (ISO 8601, default: end of the stored window) gives the state at that time: statuses come from the status
history and evidence ids are filtered to events with ts <= as_of, so nothing later leaks into an answer.

    PMEM_REPO=python-sdk python -m pmem.mcp_server        # needs data/memory/python-sdk.sqlite (scripts/build_memory.py)
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from functools import lru_cache
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from pmem.events.store import EventStore
from pmem.memory.attribution import who_changed_path
from pmem.memory.pipeline import closing_pr
from pmem.memory.retrieve import rank
from pmem.memory.store import MemoryStore

ROOT = Path(os.environ.get("PMEM_ROOT", Path(__file__).resolve().parents[2]))
REPO_ID = os.environ.get("PMEM_REPO", "python-sdk")
MAX_ITEMS = 25

mcp = MCPServer(
    name="project-memory",
    instructions=(
        "Evidence-grounded memory of a software project's history (decisions, implementation status, PR/issue "
        "state). Every record cites event ids; call get_evidence(event_id) to show the source. Records marked "
        "proposed/rejected/flagged are not current project state. All tools are read-only."
    ),
)


class Backend:
    def __init__(self, repo_id: str = REPO_ID, root: Path = ROOT):
        mem_path = root / "data" / "memory" / f"{repo_id}.sqlite"
        if not mem_path.exists():
            raise FileNotFoundError(f"{mem_path} not found: run scripts/build_memory.py --repo {repo_id} first")
        uri = f"file:{mem_path}?mode=ro"
        self.mem = MemoryStore.__new__(MemoryStore)  # read-only connection, no DDL
        self.mem.db = sqlite3.connect(uri, uri=True, check_same_thread=False)
        self.mem.db.row_factory = sqlite3.Row
        self.meta = {k: v for k, v in self.mem.db.execute("SELECT key, value FROM meta")}
        self.repo = self.meta["repo"]
        self.end_ts = self.meta["end_ts"]
        ev_path = root / "data" / "events" / f"{repo_id}.sqlite"
        self.events = EventStore.__new__(EventStore)
        self.events.db = sqlite3.connect(f"file:{ev_path}?mode=ro", uri=True, check_same_thread=False)
        self.events.db.row_factory = sqlite3.Row
        self._ts = {}

    def ts_of(self, event_id: str) -> str | None:
        if event_id not in self._ts:
            r = self.events.db.execute("SELECT ts FROM events WHERE event_id=?", (event_id,)).fetchone()
            self._ts[event_id] = r[0] if r else None
        return self._ts[event_id]

    def as_of(self, as_of: str | None) -> str:
        return min(as_of or self.end_ts, self.end_ts)

    def evidence(self, rec, as_of: str) -> list[str]:
        return [e for e in rec.evidence if (self.ts_of(e) or "9") <= as_of]

    def view(self, rec, status: str, as_of: str) -> dict:
        ev = self.evidence(rec, as_of)
        d = {"record_id": rec.record_id, "entity": rec.entity, "attribute": rec.attribute, "value": rec.value,
             "type": rec.rtype, "status_as_of": status, "valid_from": rec.valid_from, "evidence_event_ids": ev[:5]}
        if status == "superseded":
            if rec.superseded_by is None:
                d["status_as_of"] = "rejected_proposal"
                d["note"] = f"PR #{closing_pr(rec)} closed without merging at {rec.valid_to}"
            else:
                d["valid_to"], d["superseded_by"] = rec.valid_to, rec.superseded_by
        if status == "proposed" and rec.source_pr:
            d["note"] = f"proposed in PR #{rec.source_pr}, not merged as of {as_of}"
        if status == "flagged":
            d["note"] = f"unresolved conflict: {rec.status_reason}"
        return d


@lru_cache(maxsize=1)
def backend() -> Backend:
    return Backend()


@lru_cache(maxsize=1)
def _embed_fn():
    from pmem.embed import embed

    model = "BAAI/bge-small-en-v1.5"
    return lambda texts, query=False: embed(texts, model, query=query)


@mcp.tool()
def get_project_state(topic: str, as_of: str | None = None) -> str:
    """Current state of the project about `topic`: active records first (decisions, implementation status), then open
    proposals (unmerged PRs) and unresolved conflicts, each with the event ids that support it. Use the evidence ids
    with get_evidence to show sources. `as_of` (ISO 8601) gives the state at an earlier time."""
    b = backend()
    t = b.as_of(as_of)
    vis = [(r, s) for r, s in b.mem.as_of(t) if s in ("active", "proposed", "flagged")]
    items = [(f"{r.entity} {r.attribute} {r.value}", f"{r.entity} {r.attribute} {r.value}") for r, _ in vis]
    idx = rank(topic, items, 10**9, _embed_fn())[:MAX_ITEMS]
    out = {"repo": b.repo, "as_of": t, "topic": topic,
           "active": [b.view(*vis[i], t) for i in idx if vis[i][1] == "active"],
           "open_proposals": [b.view(*vis[i], t) for i in idx if vis[i][1] == "proposed"][:8],
           "conflicts": [b.view(*vis[i], t) for i in idx if vis[i][1] == "flagged"][:5]}
    return json.dumps(out, indent=1)


@mcp.tool()
def get_history(entity: str, as_of: str | None = None) -> str:
    """Every record of an entity key (e.g. 'mcpserver.module_location') in time order, including superseded and rejected
    ones, with the reconciliation decisions that changed it and the evidence for each change. If the key is not exact,
    the closest keys are listed instead."""
    b = backend()
    t = b.as_of(as_of)
    vis = [(r, s) for r, s in b.mem.as_of(t) if r.entity == entity]
    if not vis:
        keys = b.mem.entity_keys()
        words = set(re.findall(r"[a-z0-9]+", entity.lower()))
        close = sorted(keys, key=lambda k: -len(words & set(re.findall(r"[a-z0-9]+", k.lower()))))[:15]
        return json.dumps({"entity": entity, "found": False, "closest_entity_keys": close}, indent=1)
    rids = {r.record_id for r, _ in vis}
    decisions = []
    for row in b.mem.db.execute("SELECT * FROM audit_log ORDER BY rowid"):
        ts = b.ts_of(row["event_id"])
        if ts is None or ts > t or row["decision"] in ("REJECT",):
            continue
        claim = json.loads(row["claim_json"]) if row["claim_json"] else None
        if row["candidate_id"] in rids or (claim and claim.get("entity") == entity):
            decisions.append({"event_id": row["event_id"], "ts": ts, "decision": row["decision"],
                              "reason": row["reason"], "relation": row["relation"], "against_record": row["candidate_id"],
                              "claim_value": claim.get("value") if claim else None})
    return json.dumps({"entity": entity, "as_of": t, "records": [b.view(r, s, t) for r, s in vis],
                       "decisions": decisions[-30:]}, indent=1)


@mcp.tool()
def who_changed(path_or_entity: str, as_of: str | None = None) -> str:
    """Who changed a file path (latest commit on main touching it: author, commit, PR) or an entity key (actors of the
    evidence events behind its records). Deterministic: read from the event store, never generated."""
    b = backend()
    t = b.as_of(as_of)
    if "/" in path_or_entity or re.search(r"\.\w{1,5}$", path_or_entity):
        hit = who_changed_path(b.events, b.repo, path_or_entity, t)
        return json.dumps({"path": path_or_entity, "as_of": t, "latest_commit": hit} if hit else
                          {"path": path_or_entity, "as_of": t, "found": False}, indent=1)
    out = []
    for r, s in b.mem.as_of(t):
        if r.entity != path_or_entity:
            continue
        for eid in b.evidence(r, t):
            e = b.events.get(eid, t)
            if e:
                out.append({"record_id": r.record_id, "value": r.value, "status_as_of": s, "actor": e.actor,
                            "actor_role": e.actor_role, "event_id": eid, "kind": e.kind, "ts": e.ts})
    return json.dumps({"entity": path_or_entity, "as_of": t, "changes": out[-30:], "found": bool(out)}, indent=1)


@mcp.tool()
def get_evidence(event_id: str) -> str:
    """The raw source event behind a record: kind, time, actor, title, body and a diff excerpt."""
    b = backend()
    e = b.events.get(event_id, "9999")
    if e is None:
        return json.dumps({"event_id": event_id, "found": False})
    diff = (e.diff or "")
    return json.dumps({"event_id": e.event_id, "kind": e.kind, "ts": e.ts, "actor": e.actor, "actor_role": e.actor_role,
                       "authority": e.authority, "parent": e.parent_id, "title": e.title,
                       "body": (e.body or "")[:4000], "files": (e.files or [])[:30],
                       "diff_excerpt": diff[:3000] + ("\n[truncated]" if len(diff) > 3000 else ""),
                       "url": _url(b.repo, e)}, indent=1)


@mcp.tool()
def list_conflicts(as_of: str | None = None) -> str:
    """Records flagged as unresolved conflicts: a newer claim contradicts a current record but failed a rule (not later,
    lower authority, or low model agreement). Each shows the failed rule and both sides' evidence."""
    b = backend()
    t = b.as_of(as_of)
    out = [b.view(r, s, t) for r, s in b.mem.as_of(t) if s == "flagged"]
    return json.dumps({"as_of": t, "n": len(out), "conflicts": out[-40:]}, indent=1)


def _url(repo: str, e) -> str | None:
    m = re.match(r"(pr|issue):(\d+)", e.event_id)
    if m:
        return f"https://github.com/{repo}/{'pull' if m.group(1) == 'pr' else 'issues'}/{m.group(2)}"
    if e.kind == "commit":
        return f"https://github.com/{repo}/commit/{e.source_id}"
    return None


def main() -> None:
    mcp.run("stdio")


if __name__ == "__main__":
    main()
