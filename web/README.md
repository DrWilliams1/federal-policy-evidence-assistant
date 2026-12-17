# Static dashboard template

`template.html` is a self-contained dashboard. The build step replaces the single
`__POLICY_DATA_JSON__` marker with the collection, exported search index,
evaluation report, and run history. Escape `<` as `\u003c` in the serialized JSON
so source text cannot terminate the data script element.

No third-party scripts, fonts, analytics, or runtime API calls are used. The
finished HTML can be opened locally or served as a static site.

## Search contract

`index` contains `stopwords`, `idf`, `avgdl`, `k1`, `b`, and `documents`.
Each index document contains `document_number`, `length`, and a `terms`
object mapping token to frequency.

Query terms are unique matches of `[a-z0-9]+` after lowercasing and removing
the supplied stopword list. Per-document score is:

```
sum(idf[t] * (f[t] * (k1 + 1)) /
    (f[t] + k1 * (1 - b + b * document_length / avgdl)))
```

Only positive-scoring records appear for nonempty queries. Equal scores sort by
document number ascending. An empty query browses by publication date, newest
first. Filters are applied before ranking. The global `policyEvidence.search`
helper returns document numbers and scores for browser/Python parity checks.

## Presentation rules

- Topic labels represent configured discovery-query membership.
- Source passages and source abstracts are labeled separately. Without a query,
  browsing prefers the source abstract when available; matching passages remain
  the basis for queried excerpts.
- Retrieval scores are never presented as confidence percentages.
- Evaluations are explicitly labeled as measurements on the frozen reference
  corpus, not measurements of the latest live collection.
- Last collection success and dashboard-build timestamps are separate and
  displayed in UTC.
- All source text uses safe DOM text nodes. CSV export quotes fields and prefixes
  spreadsheet formula-leading characters.
- Date, topic, agency, and publication-type filters; pagination; keyboard-operated
  tabs; full-passage expansion; and export run entirely in the browser.

Missing data is left unknown rather than replaced with invented metrics.

## Editorial dashboard layout

The interface uses navy navigation, serif display typography, a restrained rust
accent, full-width document rows, and a publication-date rail. Collection context
is derived from the embedded records. It is displayed beside results on desktop
and below them on small screens. The retrieval comparison is a semantic table.

Small screens receive a horizontal masthead, full-width headline, and initially
collapsed filter disclosure. Controls keep their labels, and capped source text
remains identified at every width. Switching views returns to the top. Search
and filters retain their state across view changes. The `/` key focuses search.

The visual and functional revision reports are in `reports/`. This revision does
not change source collection, retrieval scores, or evaluation judgments.
