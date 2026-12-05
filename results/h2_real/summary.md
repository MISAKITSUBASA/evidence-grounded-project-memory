# H2 on real data: rule-gated vs LLM-only updates

| repo | comparison | rules SUPERSEDE | rules FLAG | rules ADD_PROPOSED | LLM-only SUPERSEDE | LLM-only FLAG |
|---|---|---|---|---|---|---|
| litestar | full replay | 10 | 2 | 10 | 9 | 6 |
| litestar | counterfactual (same state) | 10 | 2 | 10 | 16 | 8 |
| python-sdk | counterfactual (same state) | 175 | 64 | 1077 | 848 | 540 |
