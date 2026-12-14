# Verifier evaluation (dev split)

64 claims from 15 items (0 student-verified): {'gold': 15, 'number': 10, 'uncited': 15, 'fabricated': 15, 'trial': 8, 'direction': 1}. NLI: on.

| checks | number caught | trial caught | direction caught | uncited caught | fabricated caught | false alarm on gold | precision | recall | F1 | ms/claim |
|---|---|---|---|---|---|---|---|---|---|---|
| citation only | 0/10 (0.00) | 0/8 (0.00) | 0/1 (0.00) | 15/15 (1.00) | 0/15 (0.00) | 0/15 (0.00) | 1.0 | 0.306 | 0.469 | 0.31 |
| numbers only | 10/10 (1.00) | 0/8 (0.00) | 0/1 (0.00) | 1/15 (0.07) | 15/15 (1.00) | 1/15 (0.07) | 0.963 | 0.531 | 0.684 | 0.36 |
| entities only | 0/10 (0.00) | 8/8 (1.00) | 0/1 (0.00) | 0/15 (0.00) | 0/15 (0.00) | 0/15 (0.00) | 1.0 | 0.163 | 0.281 | 4.23 |
| nli only | 8/10 (0.80) | 5/8 (0.62) | 0/1 (0.00) | 7/15 (0.47) | 1/15 (0.07) | 7/15 (0.47) | 0.75 | 0.429 | 0.545 | 18.75 |
| citation+numbers | 10/10 (1.00) | 0/8 (0.00) | 0/1 (0.00) | 15/15 (1.00) | 15/15 (1.00) | 1/15 (0.07) | 0.976 | 0.816 | 0.889 | 0.33 |
| citation+numbers+entities | 10/10 (1.00) | 8/8 (1.00) | 0/1 (0.00) | 15/15 (1.00) | 15/15 (1.00) | 1/15 (0.07) | 0.98 | 0.98 | 0.98 | 3.23 |
| full (all four) | 10/10 (1.00) | 8/8 (1.00) | 0/1 (0.00) | 15/15 (1.00) | 15/15 (1.00) | 8/15 (0.53) | 0.857 | 0.98 | 0.914 | 13.06 |

False alarms on gold claims are listed in claims_<split>.jsonl (kind=gold, flagged=true): each one is either a verifier error or a reference-answer number that is not in the cited chunk (check which).
