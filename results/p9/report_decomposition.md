# P9 ablation: multi-step retrieval (4D)

Queries that name >= 2 trials. Coverage = share of the named trials with at least one retrieved chunk about that trial in the top-k (k from config).

| split | queries | trials named | coverage: one retrieval | coverage: decomposed plan | queries improved |
|---|---|---|---|---|---|
| dev | 4 | 14 | 1.0 | 1.0 | 0 |
| test | 7 | 21 | 0.952 | 1.0 | 1 |
