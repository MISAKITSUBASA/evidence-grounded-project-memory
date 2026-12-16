# Human scoring vs automatic judge

200 blinded answers (100 per repository, 50 per checker per repository). `partially` counts as incorrect (strict) or correct (lenient).

| group | n | agreement strict | kappa strict | agreement lenient | kappa lenient | human correct | judge correct |
|---|---|---|---|---|---|---|---|
| all | 200 | 0.975 | 0.952 | 0.970 | 0.941 | 112–117 | 111 |
| repo=litestar | 100 | 0.980 | 0.960 | 0.990 | 0.979 | 59–61 | 60 |
| repo=python-sdk | 100 | 0.970 | 0.944 | 0.950 | 0.904 | 53–56 | 51 |
| checker=MZ | 100 | 0.990 | 0.980 | 0.990 | 0.980 | 56–56 | 55 |
| checker=QT | 100 | 0.960 | 0.925 | 0.950 | 0.901 | 56–61 | 56 |
| method=llm | 103 | 0.951 | 0.648 | 0.942 | 0.388 | 96–101 | 95 |
| method=string | 16 | 1.000 | – | 1.000 | – | 16–16 | 16 |
| method=unknown_flag | 81 | 1.000 | – | 1.000 | – | 0–0 | 0 |

## Disagreements (strict), 5

| repo | row | qid | config | method | judge | human | notes |
|---|---|---|---|---|---|---|---|
| litestar | 59 | litestar-ai-002 | 2_rolling_summary | llm | abstain | partially |  |
| litestar | 67 | litestar-ai-004 | 4_append_only | llm | correct | partially |  |
| python-sdk | 49 | python-sdk-ai-018 | 3_rag | llm | abstain | partially |  |
| python-sdk | 77 | python-sdk-ai-033 | 3L_rag_lookup | llm | incorrect | correct |  |
| python-sdk | 78 | python-sdk-ai-034 | 4_append_only | llm | abstain | correct | answer truncated after 'No. The extra='; 'No' matches the reference |
