# Federal Policy Evidence Assistant: retrieval pilot

**Status: provisional, AI-authored evaluation. Independent human review has not been performed.**

Initial AI-authored pilot judgments; no independent human relevance review. Results describe this fixture and corpus only. Out-of-scope result rates measure search behavior, not generated-answer correctness.

Corpus documents: 90. Queries: 25.

| Method | Hit@5 | Judged-set recall@5 | MRR@5 | Out-of-scope empty results | Median query time (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| bm25 | 1.000 | 0.967 | 0.967 | 0.0% | 22.0127 |
| tfidf | 1.000 | 0.967 | 0.967 | 0.0% | 21.9304 |
| lsa | 1.000 | 0.967 | 0.975 | 0.0% | 20.8726 |

## Reading the measures

Hit@5 is the fraction of answerable queries with at least one judged relevant document in the first five results. Judged-set recall@5 averages the fraction of each query's labeled relevant documents retrieved. MRR@5 averages the reciprocal rank of the first labeled relevant result, counting a miss as zero. Out-of-scope empty results is a diagnostic: returning source records does not amount to generating an unsupported answer.

## Limitations

- Query authors and relevance judges are AI assistants, not independent human reviewers.
- Relevance labels are a small selected set, not exhaustive relevance judgments.
- Query writing had access to the sampled source documents.
- No claims about legal correctness, complete policy coverage, or production readiness.
- An empty search result is not proof that no relevant policy exists.
- A nonempty result for an out-of-scope query is not itself a hallucination.
- Changing the corpus or fixture affects comparability; hashes identify both.

## Reproducibility

- Corpus SHA-256: `1f9b15388e267135ffd3958c58633b421baa39a90ed4a82f83a5e3f4c1924077`
- Query fixture SHA-256: `4194018792e264360669e1d32e03eb82401981301921ec07a5ec48af705b7988`
- Matches reference corpus: `True`

Per-query rankings and metrics are saved in `evaluation.json`. Runtime retrieval does not load the evaluation answer keys.
