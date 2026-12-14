# P9 generation: model size, context length, latency

## Context length (dev, Qwen2.5-1.5B-Instruct): passages x characters per source

| passages | chars/source | median prompt tokens | value accuracy | open questions answered | abstain rate | unsupported claim rate | median generation s |
|---|---|---|---|---|---|---|---|
| 1 | 300 | 593 | 0.273 | 0.75 | 0.2 | 0.458 | 1.112 |
| 1 | 600 | 683 | 0.273 | 0.75 | 0.333 | 0.586 | 1.16 |
| 1 | 1200 | 887 | 0.273 | 0.75 | 0.4 | 0.5 | 1.16 |
| 3 | 300 | 781 | 0.364 | 1.0 | 0.133 | 0.238 | 1.113 |
| 3 | 600 | 1076 | 0.182 | 0.5 | 0.333 | 0.478 | 1.234 |
| 3 | 1200 | 1353 | 0.364 | 0.75 | 0.267 | 0.429 | 1.219 |
| 6 | 300 | 1094 | 0.182 | 1.0 | 0.2 | 0.3 | 1.056 |
| 6 | 600 | 1502 | 0.273 | 0.75 | 0.267 | 0.429 | 1.15 |
| 6 | 1200 | 2015 | 0.364 | 1.0 | 0.133 | 0.222 | 0.826 |

Chosen on dev: **6 passages x 1200 characters** (best accuracy + answered; ties -> fewer unsupported claims, then faster).

## Generator / model size (dev, 6 passages x 1200 chars)

| generator | params (B) | value accuracy | 95% CI | abstains when it should | open answered | abstain rate | unsupported claims (raw output) | median gen s | tokens/s | median end-to-end s |
|---|---|---|---|---|---|---|---|---|---|---|
| template | – | 0.455 | (0.182, 0.727) | None | 0.5 | 0.467 | 0.0 | 0.0 | None | 0.058 |
| Qwen2.5-0.5B-Instruct | 0.49 | 0.182 | (0.0, 0.455) | None | 0.0 | 0.867 | 0.842 | 0.595 | 69.5 | 1.365 |
| Qwen2.5-1.5B-Instruct | 1.54 | 0.364 | (0.091, 0.636) | None | 1.0 | 0.133 | 0.222 | 0.826 | None | 0.066 |
| Qwen2.5-3B-Instruct | 3.09 | 0.455 | (0.182, 0.727) | None | 0.75 | 0.4 | 0.19 | 1.756 | 42.8 | 2.256 |

## Generator / model size (test, 6 passages x 1200 chars)

| generator | params (B) | value accuracy | 95% CI | abstains when it should | open answered | abstain rate | unsupported claims (raw output) | median gen s | tokens/s | median end-to-end s |
|---|---|---|---|---|---|---|---|---|---|---|
| template | – | 0.61 | (0.463, 0.756) | 0.5 | 0.6 | 0.264 | 0.013 | 0.0 | None | 0.062 |
| Qwen2.5-0.5B-Instruct | 0.49 | 0.171 | (0.073, 0.293) | 0.5 | 0.0 | 0.792 | 0.823 | 0.606 | 69.1 | 1.457 |
| Qwen2.5-1.5B-Instruct | 1.54 | 0.195 | (0.073, 0.317) | 0.0 | 0.3 | 0.377 | 0.57 | 1.042 | 56.0 | 1.53 |
| Qwen2.5-3B-Instruct | 3.09 | 0.512 | (0.366, 0.683) | 1.0 | 0.8 | 0.283 | 0.239 | 1.312 | 42.5 | 1.472 |

value accuracy = the first reference value appears in the VERIFIED answer (unsupported sentences removed). Open questions (no reference value) are only counted as answered / abstained: their content needs a manual check. Latency of cached answers is the latency of the original run (GPU unless stated).
