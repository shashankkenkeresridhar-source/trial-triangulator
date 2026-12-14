# P6: Query-intent classifier (brief 4C)

Config hash `cec2cc99d5`. Labels: exact, semantic, temporal, relational, multi_hop, unanswerable.

## Data

- 402 template questions generated; **27 removed** because they were too similar to an evaluation query (MiniLM embedding cosine + TF-IDF cosine, threshold 0.85). Highest similarity kept: embedding 0.846, TF-IDF 0.84.
- Train 297 / validation 78 (validation = 3 whole templates per label, unseen wording).
- Real evaluation queries with an intent label: 57 (test + dev; written separately, never used for training or tuning). 7 'conflict' queries have no intent label. Excluded corpus-gap items (wording is ordinary; the verifier must detect them, not the intent): T50, T53, D05, D13.

## Results

| system | val accuracy | val macro-F1 | eval accuracy | eval macro-F1 | ms / query |
|---|---|---|---|---|---|
| rule_router | 0.3718 | 0.2997 | 0.5614 | 0.4396 | – |
| tfidf_lr | 0.3718 | 0.3408 | 0.6667 | 0.6209 | 1.109 |
| distilbert | 0.641 | 0.6607 | 0.8246 | 0.7699 | 2.26 |

The rule-based router has no 'unanswerable' class, so it cannot score on those queries by design.

DistilBERT: 66,958,086 parameters, trained on cuda in 3.6 s.

| epoch | train loss | val accuracy |
|---|---|---|
| 1 | 1.6914 | 0.4615 |
| 2 | 1.0925 | 0.6282 |
| 3 | 0.5808 | 0.6538 |
| 4 | 0.3411 | 0.641 |

Conflict queries were predicted as: {'multi_hop': 6, 'exact': 1}

### rule_router: evaluation queries

```
              precision    recall  f1-score   support

       exact       0.76      0.81      0.79        16
    semantic       0.20      0.10      0.13        10
    temporal       0.80      0.40      0.53        10
  relational       0.36      0.89      0.52         9
   multi_hop       0.75      0.60      0.67        10
unanswerable       0.00      0.00      0.00         2

    accuracy                           0.56        57
   macro avg       0.48      0.47      0.44        57
weighted avg       0.58      0.56      0.54        57

```
Confusion (rows = true, columns = predicted, order ['exact', 'semantic', 'temporal', 'relational', 'multi_hop', 'unanswerable']): [[13, 0, 1, 1, 1, 0], [1, 1, 0, 8, 0, 0], [1, 0, 4, 4, 1, 0], [1, 0, 0, 8, 0, 0], [0, 3, 0, 1, 6, 0], [1, 1, 0, 0, 0, 0]]

### tfidf_lr: evaluation queries

```
              precision    recall  f1-score   support

       exact       0.77      0.62      0.69        16
    semantic       1.00      0.40      0.57        10
    temporal       0.82      0.90      0.86        10
  relational       0.86      0.67      0.75         9
   multi_hop       0.82      0.90      0.86        10
unanswerable       0.00      0.00      0.00         2

    accuracy                           0.67        57
   macro avg       0.71      0.58      0.62        57
weighted avg       0.81      0.67      0.71        57

```
Confusion (rows = true, columns = predicted, order ['exact', 'semantic', 'temporal', 'relational', 'multi_hop', 'unanswerable']): [[10, 0, 2, 0, 1, 3], [0, 4, 0, 0, 0, 6], [0, 0, 9, 1, 0, 0], [2, 0, 0, 6, 0, 1], [0, 0, 0, 0, 9, 1], [1, 0, 0, 0, 1, 0]]

### distilbert: evaluation queries

```
              precision    recall  f1-score   support

       exact       0.92      0.75      0.83        16
    semantic       1.00      0.90      0.95        10
    temporal       0.71      1.00      0.83        10
  relational       1.00      0.89      0.94         9
   multi_hop       0.78      0.70      0.74        10
unanswerable       0.25      0.50      0.33         2

    accuracy                           0.82        57
   macro avg       0.78      0.79      0.77        57
weighted avg       0.86      0.82      0.83        57

```
Confusion (rows = true, columns = predicted, order ['exact', 'semantic', 'temporal', 'relational', 'multi_hop', 'unanswerable']): [[12, 0, 2, 0, 1, 1], [0, 9, 0, 0, 0, 1], [0, 0, 10, 0, 0, 0], [1, 0, 0, 8, 0, 0], [0, 0, 2, 0, 7, 1], [0, 0, 0, 0, 1, 1]]

