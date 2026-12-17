# Next development steps

## Version 0.1: delivered engineering baseline

Real-source ingestion, bounded snapshots, source-linked search, a portable dashboard, BM25/TF-IDF/LSA comparison, frozen pilot judgments, local API, and daily workflow configuration.

## Next evidence gate: independent relevance review

Review all pilot questions and source judgments. Add difficult negative questions and queries written without viewing the corpus. Reserve a separate test set before changing retrieval parameters. Report disagreements and the resolution procedure. Until then, retain the provisional label.

## Improve coverage

Make source-page coverage configurable, retain a compact historical document store, and retrieve relevant sections of long documents beyond the current character cap. Validate that expanded coverage improves task performance without causing excessive run time or data growth.

## Compare a pretrained semantic retriever

Add a locally run embedding model with a pinned model version and license. Compare against the frozen lexical baseline, using a new held-out question set for selection. Report quality, memory, and latency together. Do not choose a model only because it is newer or more complex.

## Optional generated answers

Introduce a local language model only after retrieval quality is understood. Require source passage identifiers, evaluate whether each generated claim is supported, and measure behavior on unanswerable and conflicting-source cases. Preserve the source-search mode when generation is unavailable.

## Reliability history

Record at least seven actual daily scheduled runs. Measure collection success, source freshness, body-coverage changes, duplicate handling, and deployment success. A configured schedule, a manual run, and a week of operation are separate pieces of evidence.
