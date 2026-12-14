# P9 generation: model size, context length, latency

## Context length (dev, Qwen2.5-1.5B-Instruct): passages x characters per source

| passages | chars/source | median prompt tokens | value accuracy | open questions answered | abstain rate | unsupported claim rate | median generation s |
|---|---|---|---|---|---|---|---|
| 1 | 300 | 593 | 0.273 | 0.75 | 0.2 | 0.458 | 1.112 |
| 1 | 600 | 683 | 0.273 | 0.75 | 0.267 | 0.536 | 0.976 |
| 1 | 1200 | 887 | 0.273 | 0.75 | 0.333 | 0.45 | 1.125 |
| 3 | 300 | 781 | 0.364 | 1.0 | 0.133 | 0.158 | 1.113 |
| 3 | 600 | 1076 | 0.182 | 0.5 | 0.333 | 0.478 | 1.234 |
| 3 | 1200 | 1353 | 0.364 | 0.75 | 0.2 | 0.381 | 1.147 |
| 6 | 300 | 1077 | 0.182 | 1.0 | 0.2 | 0.3 | 1.051 |
| 6 | 600 | 1456 | 0.273 | 0.75 | 0.267 | 0.4 | 1.148 |
| 6 | 1200 | 2015 | 0.364 | 1.0 | 0.133 | 0.222 | 0.826 |

Chosen on dev: **3 passages x 300 characters** (best accuracy + answered; ties -> fewer unsupported claims, then faster).

## Generator / model size (dev, 3 passages x 300 chars)

| generator | params (B) | value accuracy | 95% CI | abstains when it should | open answered | abstain rate | unsupported claims (raw output) | median gen s | tokens/s | median end-to-end s |
|---|---|---|---|---|---|---|---|---|---|---|
| template | – | 0.455 | (0.182, 0.727) | None | 0.5 | 0.333 | 0.074 | 0.0 | None | 0.082 |
| Qwen2.5-0.5B-Instruct | 0.49 | 0.091 | (0.0, 0.273) | None | 0.0 | 0.8 | 0.85 | 0.635 | 71.8 | 0.112 |
| Qwen2.5-1.5B-Instruct | 1.54 | 0.364 | (0.091, 0.636) | None | 1.0 | 0.133 | 0.158 | 1.113 | None | 0.055 |
| Qwen2.5-3B-Instruct | 3.09 | 0.364 | (0.091, 0.636) | None | 0.75 | 0.533 | 0.353 | 0.588 | 45.7 | 0.064 |

## Generator / model size (test, 3 passages x 300 chars)

| generator | params (B) | value accuracy | 95% CI | abstains when it should | open answered | abstain rate | unsupported claims (raw output) | median gen s | tokens/s | median end-to-end s |
|---|---|---|---|---|---|---|---|---|---|---|
| template | – | 0.61 | (0.463, 0.756) | 0.5 | 0.6 | 0.226 | 0.058 | 0.0 | None | 0.062 |
| Qwen2.5-0.5B-Instruct | 0.49 | 0.073 | (0.0, 0.171) | 0.5 | 0.1 | 0.774 | 0.846 | 0.651 | 71.7 | 0.096 |
| Qwen2.5-1.5B-Instruct | 1.54 | 0.317 | (0.195, 0.463) | 0.0 | 0.6 | 0.189 | 0.321 | 0.884 | 59.2 | 0.061 |
| Qwen2.5-3B-Instruct | 3.09 | 0.488 | (0.341, 0.659) | 1.0 | 0.4 | 0.472 | 0.312 | 0.88 | 39.4 | 0.055 |

value accuracy = the first reference value appears in the VERIFIED answer (unsupported sentences removed). Open questions (no reference value) are only counted as answered / abstained: their content needs a manual check. Latency of cached answers is the latency of the original run (GPU unless stated).
