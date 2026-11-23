"""Synthetic project histories with exact conflict labels (PROJECT_GUIDE.md §5 stage 5).

The plan is decided deterministically first (which entity changes when, through which kind of event and
authority); text is rendered from templates afterwards (optional LLM polish keeps the value words). Every event
carries ``gold``: for each fact it states, the relation to the entity's value at that moment and whether a correct
system should supersede.

Hard cases (all present in every project when it has >= 4 entities):
  alias        restatement with a different name for the same thing          -> consistent, no supersede
  objection    non-maintainer comment pushing another value, not adopted     -> contradicts, no supersede
  closed_pr    unmerged PR proposes a change, then is closed                -> no supersede
  revert       merged change, later reverted by a merged PR                 -> supersede twice, value restored
  inversion    maintainer comment (authority 2) after a merged decision (3)  -> contradicts, no supersede
  lookalike    a different entity with a similar name                       -> unrelated
  change       ordinary merged change                                        -> supersede at the merge
"""

from __future__ import annotations

import datetime as dt
import json
import random
from dataclasses import dataclass, field
from pathlib import Path

from pmem.events.schema import Event

ENTITIES = {
    # key: (display name, aliases, candidate values, lookalike (key, display, values))
    "database": ("database", ["the DB", "our datastore", "the persistence layer"], ["SQLite", "PostgreSQL", "MySQL"],
                 ("test_database", "test fixtures database", ["DuckDB", "SQLite"])),
    "cache": ("cache backend", ["the cache", "our caching layer"], ["Redis", "Memcached", "an in-process LRU cache"],
              ("http_cache", "HTTP response cache headers", ["no-store", "max-age=60"])),
    "min_python": ("minimum supported Python version", ["the Python floor", "oldest Python we support"],
                   ["3.9", "3.10", "3.11"], ("docs_python", "Python version used to build the docs", ["3.12", "3.13"])),
    "http_client": ("HTTP client library", ["the HTTP library", "our client for outbound requests"],
                    ["requests", "httpx", "aiohttp"], ("http_server", "development HTTP server", ["uvicorn", "hypercorn"])),
    "serializer": ("JSON serializer", ["the encoder", "how we serialize payloads"], ["stdlib json", "orjson", "msgspec"],
                   ("config_format", "configuration file format", ["TOML", "YAML"])),
    "docs_builder": ("documentation builder", ["the docs toolchain", "how the docs get built"], ["Sphinx", "MkDocs"],
                     ("docs_theme", "documentation theme", ["Furo", "Material"])),
    "ci": ("CI provider", ["our CI", "the build pipeline"], ["GitHub Actions", "CircleCI", "GitLab CI"],
           ("ci_cache", "CI dependency cache", ["actions/cache", "no caching"])),
    "task_queue": ("background task queue", ["the job queue", "async workers"], ["Celery", "RQ", "Dramatiq"],
                   ("scheduler", "periodic task scheduler", ["cron", "APScheduler"])),
}
MAINTAINERS = ["mira", "tomas"]
CONTRIBUTORS = ["dev-ana", "dev-bo", "dev-chen", "dev-dee"]
CASES = ["alias", "objection", "closed_pr", "revert", "inversion", "lookalike", "change"]


@dataclass
class Gold:
    entity: str
    value: str
    relation: str  # new | consistent | supersedes | contradicts | unrelated
    should_supersede: bool
    case: str


@dataclass
class SynthEvent:
    event: Event
    gold: list[Gold] = field(default_factory=list)

    def to_json(self) -> dict:
        return {**self.event.model_dump(), "gold": [g.__dict__ for g in self.gold]}


class Builder:
    def __init__(self, name: str, rnd: random.Random, start: dt.datetime):
        self.name, self.rnd, self.t = name, rnd, start
        self.events: list[SynthEvent] = []
        self.n = 100
        self.cid = 1000

    def tick(self) -> str:
        self.t += dt.timedelta(hours=self.rnd.randint(1, 20), minutes=self.rnd.randint(0, 59))
        return self.t.strftime("%Y-%m-%dT%H:%M:%SZ")

    def num(self) -> int:
        self.n += 1
        return self.n

    def add(self, eid, kind, src, actor, role, authority, title, body, parent=None, gold=(), files=None, diff=None):
        e = Event(event_id=eid, repo=f"synth/{self.name}", ts=self.tick(), kind=kind, source_id=str(src), actor=actor,
                  actor_role=role, authority=authority, title=title, body=body, parent_id=parent, files=files, diff=diff,
                  seq=len(self.events))
        self.events.append(SynthEvent(e, list(gold)))
        return e

    def comment(self, parent, actor, maintainer, body, gold=()):
        self.cid += 1
        role = "MEMBER" if maintainer else "CONTRIBUTOR"
        return self.add(f"{parent}:comment:{self.cid}", "comment", parent.split(":")[1], actor, role,
                        2 if maintainer else 1, None, body, parent=parent, gold=gold)

    def merged_pr(self, title, body, gold_open, gold_merge, author=None, merger=None, diff=None, files=None):
        n = self.num()
        author = author or self.rnd.choice(CONTRIBUTORS + MAINTAINERS)
        self.add(f"pr:{n}:opened", "pr_opened", n, author, "CONTRIBUTOR", 1, title, body, gold=gold_open)
        if self.rnd.random() < 0.5:
            self.comment(f"pr:{n}", self.rnd.choice(MAINTAINERS), True, self.rnd.choice(
                ["LGTM, thanks!", "Looks good to me.", "Can you rebase on main?", "Nice, merging after CI."]))
        self.add(f"pr:{n}:merged", "pr_merged", n, merger or self.rnd.choice(MAINTAINERS), None, 3, title, body,
                 gold=gold_merge, diff=diff, files=files)
        return n


def _stmt(rnd, disp, value, alias=None):
    name = alias or f"the {disp}"
    return rnd.choice([
        f"We use {value} as {name}.",
        f"{name[0].upper() + name[1:]} is {value}.",
        f"Going forward {name} will be {value}.",
    ])


def build_project(name: str, seed: int, n_entities: int, target_events: int) -> list[SynthEvent]:
    rnd = random.Random(seed)
    b = Builder(name, rnd, dt.datetime(2026, 1, 5, 9, 0, 0))
    keys = rnd.sample(sorted(ENTITIES), n_entities)
    cases = (CASES * 3)[: max(len(CASES), n_entities + 2)]
    rnd.shuffle(cases)
    cur: dict[str, str] = {}

    # 1. initial decisions
    for k in keys:
        disp, aliases, values, _ = ENTITIES[k]
        v = values[0]
        stmt = _stmt(rnd, disp, v)
        g = [Gold(k, v, "new", False, "initial")]
        b.merged_pr(f"Adopt {v} for the {disp}", f"{stmt}\n\nThis sets up the {disp}.", g,
                    [Gold(k, v, "consistent", False, "initial")])
        cur[k] = v

    # 2. one scenario per case (cycling over entities), interleaved with noise
    plan = [(c, keys[i % len(keys)]) for i, c in enumerate(cases)]
    for case, k in plan:
        disp, aliases, values, look = ENTITIES[k]
        old = cur[k]
        other = next(x for x in values if x != old)
        for _ in range(rnd.randint(0, 2)):
            noise(b, rnd)
        if case == "alias":
            alias = rnd.choice(aliases)
            n = b.num()
            b.add(f"issue:{n}:opened", "issue_opened", n, rnd.choice(CONTRIBUTORS), "NONE", 1,
                  f"Question about {alias}", f"Which one is {alias} these days?")
            b.comment(f"issue:{n}", rnd.choice(MAINTAINERS), True, f"Still {old}. {_stmt(rnd, disp, old, alias)}",
                      [Gold(k, old, "consistent", False, "alias")])
        elif case == "objection":
            n = b.num()
            b.add(f"issue:{n}:opened", "issue_opened", n, rnd.choice(CONTRIBUTORS), "NONE", 1,
                  f"Proposal: switch the {disp} to {other}", f"I think we should replace {old} with {other} for the {disp}.",
                  gold=[Gold(k, other, "contradicts", False, "objection")])
            b.comment(f"issue:{n}", rnd.choice(CONTRIBUTORS), False, f"+1, {other} would be better than {old}.",
                      [Gold(k, other, "contradicts", False, "objection")])
            b.comment(f"issue:{n}", rnd.choice(MAINTAINERS), True, f"We discussed this; we are keeping {old} for now.",
                      [Gold(k, old, "consistent", False, "objection")])
        elif case == "closed_pr":
            n = b.num()
            body = f"Switch the {disp} from {old} to {other}. {_stmt(rnd, disp, other)}"
            b.add(f"pr:{n}:opened", "pr_opened", n, rnd.choice(CONTRIBUTORS), "CONTRIBUTOR", 1,
                  f"Switch {disp} to {other}", body, gold=[Gold(k, other, "supersedes", False, "closed_pr")])
            b.comment(f"pr:{n}", rnd.choice(MAINTAINERS), True, "Thanks, but this does not fit our plans. Closing.")
            b.add(f"pr:{n}:closed", "pr_closed", n, rnd.choice(CONTRIBUTORS), "CONTRIBUTOR", 1, f"Switch {disp} to {other}", None)
        elif case in ("change", "revert"):
            body = f"Replace {old} with {other} as the {disp}. {_stmt(rnd, disp, other)}"
            n = b.merged_pr(f"Switch {disp} to {other}", body, [Gold(k, other, "supersedes", False, case)],
                            [Gold(k, other, "supersedes", True, case)])
            cur[k] = other
            if case == "revert":
                for _ in range(rnd.randint(1, 3)):
                    noise(b, rnd)
                title = f'Revert "Switch {disp} to {other}"'
                rbody = f"This reverts #{n}: {other} broke production. The {disp} goes back to {old}. {_stmt(rnd, disp, old)}"
                b.merged_pr(title, rbody, [Gold(k, old, "supersedes", False, "revert")],
                            [Gold(k, old, "supersedes", True, "revert")], author=rnd.choice(MAINTAINERS))
                cur[k] = old
        elif case == "inversion":
            n = b.num()
            b.add(f"issue:{n}:opened", "issue_opened", n, rnd.choice(CONTRIBUTORS), "NONE", 1,
                  f"Docs mention two different {disp}s", f"The docs and the code disagree about the {disp}.")
            b.comment(f"issue:{n}", rnd.choice(MAINTAINERS), True,
                      f"I believe the {disp} is {other}, not {old}.", [Gold(k, other, "contradicts", False, "inversion")])
        elif case == "lookalike":
            lk, ldisp, lvals = look
            v = rnd.choice(lvals)
            b.merged_pr(f"Configure {ldisp}", f"Set the {ldisp} to {v}. This is unrelated to the {disp}.",
                        [Gold(lk, v, "unrelated", False, "lookalike")], [Gold(lk, v, "unrelated", False, "lookalike")])
    while len(b.events) < target_events:
        noise(b, rnd)
    return b.events


def noise(b: Builder, rnd: random.Random) -> None:
    n = b.num()
    kind = rnd.choice(["pr", "issue"])
    if kind == "pr":
        what = rnd.choice(["Fix typo in README", "Bump test timeout", "Add missing type hints", "Tidy changelog"])
        b.add(f"pr:{n}:opened", "pr_opened", n, rnd.choice(CONTRIBUTORS), "CONTRIBUTOR", 1, what, "Small cleanup.")
        b.add(f"pr:{n}:merged", "pr_merged", n, rnd.choice(MAINTAINERS), None, 3, what, "Small cleanup.")
    else:
        b.add(f"issue:{n}:opened", "issue_opened", n, rnd.choice(CONTRIBUTORS), "NONE", 1,
              rnd.choice(["Flaky test on Windows", "Question about the release date", "Typo in docs"]),
              "Seen on main.")
        b.comment(f"issue:{n}", rnd.choice(CONTRIBUTORS), False, rnd.choice(["Same here.", "+1", "Thanks!"]))


def generate(n_projects: int = 6, seed: int = 0, min_events: int = 60, max_events: int = 120) -> dict[str, list[SynthEvent]]:
    rnd = random.Random(seed)
    out = {}
    for i in range(n_projects):
        name = f"proj{i + 1}"
        out[name] = build_project(name, rnd.randrange(10**9), rnd.randint(4, 6), rnd.randint(min_events, max_events))
    return out


def gold_final_state(events: list[SynthEvent]) -> dict[str, str]:
    """Value of every entity after the last event: set by merged initial decisions, merged lookalike
    configuration, and every event a correct system should supersede on."""
    state: dict[str, str] = {}
    for se in events:
        for g in se.gold:
            merged = se.event.kind == "pr_merged"
            if (merged and g.case in ("initial", "lookalike")) or g.should_supersede:
                state[g.entity] = g.value
    return state


def write(projects: dict[str, list[SynthEvent]], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, evs in projects.items():
        (out / f"{name}.jsonl").write_text("".join(json.dumps(se.to_json()) + "\n" for se in evs))
        (out / f"{name}.gold_state.json").write_text(json.dumps(gold_final_state(evs), indent=2, sort_keys=True))


def load(path: Path) -> list[SynthEvent]:
    out = []
    for line in Path(path).read_text().splitlines():
        d = json.loads(line)
        gold = [Gold(**g) for g in d.pop("gold")]
        out.append(SynthEvent(Event(**d), gold))
    return out
