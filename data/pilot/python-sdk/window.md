# Evaluation window: modelcontextprotocol/python-sdk

- fetched range: 2025-12-01T00:00:00Z to 2026-12-01T18:43:07Z (10373 events after normalization)
- candidate range: 2026-01-16T09:54:54Z to 2026-06-03T14:59:19Z (3783 events); per-item details (issue timelines, PR reviews) were fetched only for items active in this range, chosen beforehand by the same score on a provisional event store without them
- window: seq 1180-4679, 2026-01-22T11:22:31Z to 2026-06-03T12:28:49Z, **3500 events**
- estimated tokens (all events rendered as in config 1, 2.1 chars/token): 2,676,058

## Why this window

Two steps. (1) On a provisional event store built without per-item details (no issue timelines or PR reviews), every 3,500-event window of the whole fetched year (265 windows, stride 25) was scored by the signals below; the best one (2026-01-16 to 2026-06-03, score 1393) set the candidate range, and details were fetched for its 1,205 active items (884 timelines/review lists). (2) After renormalizing, every window of 3500 consecutive events (stride 25, 13 windows) was scored by its reversal signals; this one scored highest.

| signal | weight | in window |
|---|---|---|
| reversal-title clues (revert, switch to, replace, migrate, deprecate, remove, rename, breaking ...) | 3 | 139 |
| reopened issues/PRs | 3 | 5 |
| PRs closed without merging | 1 | 351 |
| issues/PRs opened and closed inside the window | 1 | 501 |
| **score** | | **1284** (median window 1255, min 1226, max 1284) |

## Events by kind

| kind | events |
|---|---|
| comment | 1681 |
| pr_opened | 653 |
| pr_closed | 351 |
| pr_review | 234 |
| issue_opened | 163 |
| issue_closed | 158 |
| pr_merged | 141 |
| commit | 114 |
| issue_reopened | 5 |

## Checkpoints (questions are asked right after these events)

- seq 2054 at 2026-02-18T11:49:30Z (`issue:2021:comment:3920379535`)
- seq 2929 at 2026-03-16T13:06:14Z (`pr:2299:closed`)
- seq 3804 at 2026-05-01T00:56:52Z (`pr:2524:opened`)
- seq 4679 at 2026-06-03T12:28:49Z (`issue:1573:comment:4612299340`)
