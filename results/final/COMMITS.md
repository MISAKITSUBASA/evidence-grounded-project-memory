# Commit ids recorded in the final runs

On 2026-12-15 the history from the commit `5c76069` onward was rewritten twice: trailer lines were removed from
commit messages, and one member's author email was changed from a machine-generated address to her GitHub noreply
address. File contents are unchanged: every rewritten commit has exactly the same tree as before. Commit ids changed,
so the `git_sha` values stored in the final runs' `config.json` refer to the original ids. Use this table to find the
matching commit.

| original id (in config.json) | current id | tree (unchanged) | commit |
|---|---|---|---|
| `5c76069` | `01b6bc8` | `8fcb221` | Questions (MZ): candidate checks and hand-written questions for litestar and python-sdk |
| `bba7d27` | `e68feb2` | `dbc6bad` | Cross-check (MZ): second annotation of 3 QT questions per repo |
| `be5d146` | `3a60943` | `a527158` | Cross-check (QT): second annotation of 3 MZ questions per repo; question files for the final eval |
| `f7fb20a` | `536cd28` | `ecca3b1` | Final eval: 8 configs x 3 seeds on both repos (229 questions), tables, H3 figure, human scoring sheets |
| `ef0a220` | `aaa3779` | `748f3d1` | Check sheets (MZ): even rows of verifier spot-check, claim entity check, and decision check |
| `de35eab` | `4754b09` | `b9daf43` | Human scoring (MZ): MZ rows of the litestar and python-sdk scoring sheets |
| `fc6cf12` | `81e2d5f` | `70cb0c8` | Repo cleanup and docs for submission |
| `958a767` | `7656e0b` | `afd402a` | Final report, human scoring (QT), H2 real-data scores, judge agreement |

The final runs used `bba7d27` (all configurations except full history) and `be5d146` (full history,
`final-<repo>-cfg1-s<seed>`). The system design tag `eval-freeze` (`631c740`) is older and unchanged.
