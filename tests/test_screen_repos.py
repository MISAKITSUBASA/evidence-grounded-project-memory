import datetime as dt

import screen_repos as sr

SINCE = dt.datetime(2025, 11, 11, tzinfo=dt.timezone.utc)


def _pr(n, created, title="Add x", merged=None, closed=None, assoc="CONTRIBUTOR", login="alice",
        merged_by=None, comments=0, reviews=0, threads=0, body=""):
    return {
        "number": n, "title": title, "body": body, "createdAt": created, "mergedAt": merged,
        "closedAt": closed, "authorAssociation": assoc, "author": {"__typename": "User", "login": login},
        "mergedBy": merged_by, "comments": {"totalCount": comments}, "reviews": {"totalCount": reviews},
        "reviewThreads": {"totalCount": threads},
    }


def _issue(n, created, title="Bug", closed=None, assoc="NONE", login="bob", comments=0, body=""):
    return {
        "number": n, "title": title, "body": body, "createdAt": created, "closedAt": closed,
        "authorAssociation": assoc, "author": {"__typename": "User", "login": login},
        "comments": {"totalCount": comments},
    }


def test_is_bot():
    assert sr.is_bot("dependabot[bot]")
    assert sr.is_bot("renovate", "Bot")
    assert sr.is_bot("pre-commit-ci[bot]", "Bot")
    assert not sr.is_bot("alice")
    assert not sr.is_bot(None)


def test_window_start_twelve_months():
    now = dt.datetime(2026, 11, 11, tzinfo=dt.timezone.utc)
    assert sr.window_start(now, 12) == SINCE


def test_aggregate_counts_and_window_filter():
    commits = [
        {"oid": "a", "committedDate": "2026-01-01T00:00:00Z", "messageHeadline": "Revert \"Use sqlite\"", "message": "Revert \"Use sqlite\"\n\nbody"},
        {"oid": "b", "committedDate": "2026-02-01T00:00:00Z", "messageHeadline": "Fix", "message": "Fix"},
        {"oid": "c", "committedDate": "2025-01-01T00:00:00Z", "messageHeadline": "revert old", "message": "revert old"},  # outside
    ]
    prs = [
        _pr(1, "2026-03-01T00:00:00Z", title="Revert #5", merged="2026-03-02T00:00:00Z",
            merged_by={"__typename": "User", "login": "maint"}, comments=2, reviews=1, threads=1),
        _pr(2, "2026-04-01T00:00:00Z", title="Switch to Postgres", assoc="MEMBER", login="m2",
            closed="2026-04-03T00:00:00Z", comments=1),
        _pr(3, "2026-05-01T00:00:00Z", merged="2026-05-02T00:00:00Z",
            merged_by={"__typename": "Bot", "login": "mergify[bot]"}),
        _pr(4, "2024-05-01T00:00:00Z", title="Revert ancient", comments=100),  # outside
    ]
    issues = [
        _issue(10, "2026-06-01T00:00:00Z", title="Deprecate py3.9", comments=3, closed="2026-06-02T00:00:00Z"),
        _issue(11, "2026-07-01T00:00:00Z", assoc="OWNER", login="owner"),
    ]
    sample = [
        {"user": {"login": "x", "type": "User"}, "body": "a" * 40},
        {"user": {"login": "github-actions[bot]", "type": "Bot"}, "body": "b" * 40},
    ]
    st = sr.aggregate("o/r", SINCE, {"stargazerCount": 7, "licenseInfo": {"spdxId": "MIT"}}, commits, prs, issues, sample)

    assert st.commits == 2
    assert st.prs == 3 and st.prs_merged == 2
    assert st.issues == 2
    assert st.comments == (2 + 1 + 1) + 1 + 0 + 3
    assert st.comments_per_pr == round(5 / 3, 2)
    assert st.revert_commits == 1
    assert st.revert_prs == 1
    assert st.reversal_titles == 3  # "Revert #5", "Switch to Postgres", "Deprecate py3.9"
    assert st.maintainers == 3  # maint (merger), m2 (MEMBER), owner (OWNER); bot merger excluded
    assert st.bot_comment_share == 0.5
    assert st.stars == 7 and st.license == "MIT"
    # events: 2 commits + 3 pr_opened + 3 pr terminal + 2 issues + 1 issue_closed + 8 comments
    assert st.est_events == 2 + 3 + 3 + 2 + 1 + 8
    assert st.est_tokens > 0


def test_aggregate_empty_repo():
    st = sr.aggregate("o/r", SINCE, {}, [], [], [], [])
    assert st.prs == 0 and st.comments_per_pr == 0.0 and st.tokens_per_event == 0.0


def test_main_requires_env_token(monkeypatch, capsys):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert sr.main(["o/r"]) == 2
    assert "GITHUB_TOKEN is not set" in capsys.readouterr().err
