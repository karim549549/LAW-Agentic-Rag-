# Search comparison

24 development questions that have an expected article, asked in the user's own words (Egyptian and formal Arabic, and English). Measured on 2026-12-26.

| Method | Recall@5 | MRR | Mean seconds |
|---|---|---|---|
| **Vector (BGE-M3), used by the assistant** | 96% | 0.92 | 0.05 |
| Keyword (Postgres Arabic full text) | 42% | 0.30 | 0.01 |
| Hybrid (reciprocal rank fusion) | 92% | 0.81 | 0.05 |
| Hybrid + reranker (BGE-reranker-v2-m3, 8-bit, CPU) | 96% | 0.94 | 3.11 |

- **Why not hybrid:** dialect and English questions share few words with the statute, so keyword matches mostly add noise. Giving keywords a weight of 0.1 to 0.7 was also worse than leaving them out.
- **Why not the reranker:** it found no extra article in the top five, and the model reads all five anyway. It added about 3 seconds to each search.
- **Where hybrid is still used:** the search box on the browse page, where people type exact terms. That choice was not measured.
- **Limit:** with 24 questions, one question is 4 percentage points. Small differences here mean little.

Run it again with `eval/search_test.py`.
