# P9 chunk size (words; overlap kept at the same share; back-matter removed; plain BM25 and dense, no router)

'snippet split' = share of test items whose evidence snippet no longer fits inside one chunk (cut by a boundary). The chunk size is chosen on DEV.

| chunk words | chunks | mean words | dev BM25 hit@5 | dev dense hit@5 | test BM25 hit@5 | test dense hit@5 | test snippet split |
|---|---|---|---|---|---|---|---|
| 128 | 1835 | 105.5 | 0.133 | 0.067 | 0.275 | 0.196 | 0.0 |
| 256 | 1095 | 168.7 | 0.2 | 0.2 | 0.373 | 0.333 | 0.0 |
| 512 | 802 | 222.8 | 0.2 | 0.133 | 0.353 | 0.353 | 0.0 |
