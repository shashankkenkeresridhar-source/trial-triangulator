# P9 ablation: multi-step retrieval (4D)

## Retrieval coverage

Queries that name >= 2 trials. Coverage = share of the named trials with at least one retrieved chunk about that trial in the top-k (k from config).

| split | queries | trials named | coverage: one retrieval | coverage: decomposed plan | queries improved |
|---|---|---|---|---|---|
| dev | 4 | 14 | 1.0 | 1.0 | 0 |
| test | 7 | 21 | 0.952 | 1.0 | 1 |

## Does the final answer depend on the combined evidence? (answer level, template generator)

Score per query = named trials with >= 1 supported factual sentence in the VERIFIED answer / named trials.

| split | condition | queries | named trials covered in the answer | queries with every trial answered | value accuracy | abstained |
|---|---|---|---|---|---|---|
| dev | full (decomposed + lookup) | 4 | 0.929 | 3/4 | 0.5 | 0 |
| dev | one retrieval | 4 | 0.929 | 3/4 | 0.5 | 0 |
| dev | one passage (top-1) | 4 | 0.857 | 2/4 | 0.0 | 0 |
| test | full (decomposed + lookup) | 7 | 1.0 | 7/7 | 1.0 | 0 |
| test | one retrieval | 7 | 0.81 | 5/7 | 0.75 | 1 |
| test | one passage (top-1) | 7 | 0.762 | 4/7 | 0.25 | 1 |

If 'one passage' and 'one retrieval' cover fewer named trials than 'full', the answer depends on evidence combined from several retrieval operations (brief 4D).
