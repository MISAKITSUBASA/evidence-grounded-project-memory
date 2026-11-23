"""Read commits and diffs from a local clone (PROJECT_GUIDE.md §5 1b).

Only commits on ``git log --first-parent <branch>`` are used, i.e. the commits that actually landed
on the default branch. Author date is recorded but never used as the event time (see normalize.py).
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

SEP = "\x1e"
FSEP = "\x1f"


@dataclass
class GitCommit:
    sha: str
    author_name: str
    author_email: str
    author_date: str
    committer_name: str
    committer_email: str
    committer_date: str
    message: str
    parents: list[str] = field(default_factory=list)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, errors="replace"
    ).stdout


def clone(url: str, dest: Path) -> None:
    if (dest / ".git").exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "clone", "-q", url, str(dest)], check=True)


def head(repo: Path, branch: str) -> str:
    return git(repo, "rev-parse", branch).strip()


def first_parent_commits(repo: Path, branch: str, since: str | None = None, until_sha: str | None = None) -> list[GitCommit]:
    """Commits on the first-parent chain of ``branch`` (oldest first).

    ``since`` filters on committer date (cheap pre-filter); the event timestamp is decided later.
    """
    fmt = FSEP.join(["%H", "%P", "%an", "%ae", "%aI", "%cn", "%ce", "%cI", "%B"]) + SEP
    args = ["log", "--first-parent", f"--format={fmt}", until_sha or branch]
    if since:
        args.insert(2, f"--since={since}")
    out = git(repo, *args)
    commits = []
    for rec in out.split(SEP):
        rec = rec.strip("\n")
        if not rec:
            continue
        f = rec.split(FSEP)
        commits.append(
            GitCommit(
                sha=f[0], parents=f[1].split(), author_name=f[2], author_email=f[3], author_date=f[4],
                committer_name=f[5], committer_email=f[6], committer_date=f[7], message=f[8].strip(),
            )
        )
    commits.reverse()
    return commits


def changed_files(repo: Path, sha: str) -> list[str]:
    # --first-parent so merge commits show the change they brought into the branch
    out = git(repo, "show", "--first-parent", "--format=", "--name-only", sha)
    return [l for l in out.splitlines() if l.strip()]


def commit_diff(repo: Path, sha: str) -> str:
    return git(repo, "show", "--first-parent", "--format=", "--patch", "--no-color", sha)


def name_status(repo: Path, sha: str) -> list[tuple[str, str]]:
    """[(status, path)] for the change ``sha`` brought onto the branch; renames become D old + A new."""
    out = git(repo, "show", "--first-parent", "--format=", "--name-status", "-M", sha)
    res: list[tuple[str, str]] = []
    for line in out.splitlines():
        parts = line.split("\t")
        if not parts or not parts[0]:
            continue
        st = parts[0][0]
        if st == "R" and len(parts) == 3:
            res += [("D", parts[1]), ("A", parts[2])]
        elif len(parts) >= 2:
            res.append((st, parts[-1]))
    return res
