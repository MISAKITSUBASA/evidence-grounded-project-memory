# Relate-step variants on the 6 synthetic projects (freeze-v2 round, `docs/method_notes.md` §13)

Frozen config 5, "full" variant (rules, τ = 2/3). Only the relation-labelling call changes. Pooled over 6 projects
(538 events).

| relate | incorrect overwrite | supersedes | missed supersede | conflict P | conflict R | final state | cost |
|---|---|---|---|---|---|---|---|
| Haiku 5.5, effort low, 3 samples (frozen; `results/ablations`) | 0.175 (7/40) | 40 | 0.00 | 0.79 | 0.88 | 0.89 (33/37) | cached |
| Haiku 5.5, effort high, 3 samples (`haiku_high/`) | 0.194 (7/36) | 36 | 0.00 | 0.79 | 0.88 | 0.81 (30/37) | $0.18 |
| Sonnet 5.5, effort low, 1 sample (`sonnet_1sample/`) | 0.182 (6/33) | 33 | 0.00 | 0.80 | 0.88 | 0.84 (31/37) | $1.14 |

None is clearly better. The differences are 1–3 decisions out of about 35–40, within noise. The frozen setting stays.

Commands:

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/run_synth.py --eval proj1,proj2,proj3,proj4,proj5,proj6 --variants full --set relate_effort=high --out results/relate_variants/haiku_high
```

```bash
PYTHONPATH=scripts:src .venv/bin/python scripts/run_synth.py --eval proj1,proj2,proj3,proj4,proj5,proj6 --variants full --set relate_model=claude-sonnet-5-5 --set relate_samples=1 --out results/relate_variants/sonnet_1sample
```
