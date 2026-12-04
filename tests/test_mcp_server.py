"""MCP server: 5 read-only tools over a saved memory store; as_of hides later statuses and evidence."""

import asyncio
import json
import sqlite3

from fakes import fake_client
from pmem import mcp_server
from pmem.events.schema import Event
from pmem.events.store import EventStore, assign_seq
from pmem.memory.pipeline import ReconciledMemory


def E(eid, ts, kind, body="", src="1", authority=3, title=None, files=None, actor="alice", parent=None):
    return Event(event_id=eid, repo="o/r", ts=ts, kind=kind, source_id=src, actor=actor, authority=authority,
                 body=body, title=title, files=files, parent_id=parent)


def build(tmp_path, monkeypatch):
    evs = assign_seq([
        E("pr:1:merged", "2026-01-01T00:00:00Z", "pr_merged", "FACT db=sqlite", actor="bob"),
        E("pr:2:opened", "2026-02-01T00:00:00Z", "pr_opened", "FACT db=postgres", src="2", authority=1),
        E("pr:2:merged", "2026-03-01T00:00:00Z", "pr_merged", "FACT db=postgres", src="2", actor="carol"),
        E("c9", "2026-03-01T00:00:01Z", "commit", "x", src="abc", files=["src/db.py"], actor="dave", parent="pr:2"),
    ])
    (tmp_path / "data" / "events").mkdir(parents=True)
    (tmp_path / "data" / "memory").mkdir(parents=True)
    EventStore(tmp_path / "data/events/t.sqlite").write_all(evs)
    m = ReconciledMemory(fake_client(), repo="o/r")
    for e in evs:
        m.ingest(e)
    dest = sqlite3.connect(tmp_path / "data/memory/t.sqlite")
    m.store.db.backup(dest)
    with dest:
        dest.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
        dest.executemany("INSERT INTO meta VALUES (?,?)", [("repo", "o/r"), ("end_ts", "2026-03-01T00:00:01Z")])
    dest.close()
    b = mcp_server.Backend("t", tmp_path)
    monkeypatch.setattr(mcp_server, "backend", lambda: b)
    monkeypatch.setattr(mcp_server, "_embed_fn", lambda: None)  # lexical ranking only in tests
    return b


def test_five_tools_listed():
    tools = asyncio.run(mcp_server.mcp.list_tools())
    assert sorted(t.name for t in tools) == ["get_evidence", "get_history", "get_project_state", "list_conflicts",
                                             "who_changed"]


def test_tools_respect_as_of(tmp_path, monkeypatch):
    build(tmp_path, monkeypatch)
    now = json.loads(mcp_server.get_project_state("db choice"))
    assert [r["value"] for r in now["active"]] == ["postgres"] and "pr:2:merged" in now["active"][0]["evidence_event_ids"]
    feb = json.loads(mcp_server.get_project_state("db choice", "2026-02-15T00:00:00Z"))
    assert [r["value"] for r in feb["active"]] == ["sqlite"]
    assert [r["value"] for r in feb["open_proposals"]] == ["postgres"]
    assert all("pr:2:merged" not in r["evidence_event_ids"] for r in feb["open_proposals"])  # later evidence hidden
    h = json.loads(mcp_server.get_history("db"))
    st = {r["value"]: r["status_as_of"] for r in h["records"]}
    assert st == {"sqlite": "superseded", "postgres": "active"}
    assert any(d["decision"] == "PROMOTE" for d in h["decisions"])
    assert json.loads(mcp_server.get_history("dbx"))["found"] is False
    w = json.loads(mcp_server.who_changed("src/db.py"))
    assert w["latest_commit"]["actor"] == "dave"
    assert json.loads(mcp_server.who_changed("src/db.py", "2026-02-01T00:00:00Z"))["found"] is False
    ev = json.loads(mcp_server.get_evidence("pr:2:merged"))
    assert ev["actor"] == "carol" and ev["url"] == "https://github.com/o/r/pull/2"
    assert json.loads(mcp_server.list_conflicts())["n"] == 0


def test_memory_db_opened_read_only(tmp_path, monkeypatch):
    b = build(tmp_path, monkeypatch)
    try:
        b.mem.db.execute("DELETE FROM records")
        raise AssertionError("write succeeded")
    except sqlite3.OperationalError:
        pass
