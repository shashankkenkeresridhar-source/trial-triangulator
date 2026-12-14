# Verifier evaluation (test split)

242 claims from 53 items (0 student-verified): {'gold': 55, 'number': 34, 'trial': 38, 'uncited': 55, 'fabricated': 51, 'direction': 9}. NLI: on.

| checks | number caught | trial caught | direction caught | uncited caught | fabricated caught | false alarm on gold | precision | recall | F1 | ms/claim |
|---|---|---|---|---|---|---|---|---|---|---|
| citation only | 0/34 (0.00) | 0/38 (0.00) | 0/9 (0.00) | 55/55 (1.00) | 0/51 (0.00) | 0/55 (0.00) | 1.0 | 0.294 | 0.455 | 0.35 |
| numbers only | 34/34 (1.00) | 2/38 (0.05) | 0/9 (0.00) | 4/55 (0.07) | 51/51 (1.00) | 4/55 (0.07) | 0.958 | 0.487 | 0.645 | 0.4 |
| entities only | 0/34 (0.00) | 38/38 (1.00) | 0/9 (0.00) | 0/55 (0.00) | 0/51 (0.00) | 0/55 (0.00) | 1.0 | 0.203 | 0.338 | 3.58 |
| nli only | 13/34 (0.38) | 11/38 (0.29) | 3/9 (0.33) | 18/55 (0.33) | 7/51 (0.14) | 18/55 (0.33) | 0.743 | 0.278 | 0.405 | 12.44 |
| citation+numbers | 34/34 (1.00) | 2/38 (0.05) | 0/9 (0.00) | 55/55 (1.00) | 51/51 (1.00) | 4/55 (0.07) | 0.973 | 0.759 | 0.853 | 0.37 |
| citation+numbers+entities | 34/34 (1.00) | 38/38 (1.00) | 0/9 (0.00) | 55/55 (1.00) | 51/51 (1.00) | 4/55 (0.07) | 0.978 | 0.952 | 0.965 | 2.91 |
| full (all four) | 34/34 (1.00) | 38/38 (1.00) | 3/9 (0.33) | 55/55 (1.00) | 51/51 (1.00) | 19/55 (0.34) | 0.905 | 0.968 | 0.935 | 10.91 |

False alarms on gold claims are listed in claims.jsonl (kind=gold, flagged=true): each one is either a verifier error or a reference-answer number that is not in the cited chunk (check which).
