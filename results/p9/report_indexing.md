# P9 exact vs approximate indexing (test queries; search repeated 20x)

recall@10 vs exact = share of the exact top-10 that the index returns. With ~1000 vectors exact search is already sub-millisecond, so HNSW can only lose recall here; it would pay off at millions of chunks.

| model | index | recall@10 vs exact | build ms | ms/query |
|---|---|---|---|---|
| all-MiniLM-L6-v2 | flat (exact) | 1.0 | 0.9 | 0.0022 |
| all-MiniLM-L6-v2 | hnsw M=16 ef=16 | 0.973 | 68.5 | 0.0017 |
| all-MiniLM-L6-v2 | hnsw M=32 ef=64 | 0.996 | 67.5 | 0.0022 |
| all-MiniLM-L6-v2 | hnsw M=32 ef=128 | 1.0 | 67.6 | 0.0033 |
| bge-small-en-v1.5 | flat (exact) | 1.0 | 0.3 | 0.0027 |
| bge-small-en-v1.5 | hnsw M=16 ef=16 | 0.945 | 73.6 | 0.0013 |
| bge-small-en-v1.5 | hnsw M=32 ef=64 | 0.998 | 73.1 | 0.0025 |
| bge-small-en-v1.5 | hnsw M=32 ef=128 | 1.0 | 73.1 | 0.0034 |
| pubmedbert-base-embeddings | flat (exact) | 1.0 | 1.0 | 0.0037 |
| pubmedbert-base-embeddings | hnsw M=16 ef=16 | 0.963 | 83.2 | 0.0015 |
| pubmedbert-base-embeddings | hnsw M=32 ef=64 | 0.994 | 84.4 | 0.0026 |
| pubmedbert-base-embeddings | hnsw M=32 ef=128 | 0.998 | 82.5 | 0.0039 |
