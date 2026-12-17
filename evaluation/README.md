# Retrieval evaluation protocol

This directory contains a small **AI-authored pilot judgment set**. It is not an independently reviewed benchmark, and its scores do not establish production readiness or legal accuracy.

## Design

- Write and freeze the queries after reading the source corpus but before inspecting retrieval scores.
- Keep evaluation answer keys out of the search index and retrieval code.
- Include task-focused questions with evidence-backed document labels and a separate set of out-of-scope probes.
- Compare BM25, TF-IDF cosine similarity, and latent semantic analysis on the same corpus and questions.
- Report hit@5, judged-set recall@5, and MRR@5 on answerable tasks.
- Report empty/nonempty result rates on out-of-scope probes separately. These are search diagnostics, not hallucination rates.
- Preserve corpus and fixture hashes so later changes can be identified.

## Interpretation

The relevant-document sets are selected judgments, not exhaustive lists of every potentially relevant item. Recall is therefore **recall against these labels**, not recall across the entire Federal Register.

A source-retrieval system can show tangential records for an unsupported question without making any factual claim. The application must avoid presenting those records as a validated answer. Conversely, an empty result does not prove that a relevant policy does not exist elsewhere or under different wording.

The next validation step is independent human review of the queries and labels, followed by a separate held-out task set. Do not repeatedly tune against this small pilot and then describe its scores as unseen-test performance.

## Human review handoff

`human_review.csv` leaves reviewer decisions blank. A reviewer should inspect the linked original documents before seeing the retrieval rankings, record whether each relevance judgment is supported, add any missed relevant documents, and explain disagreements. Blank cells mean **not reviewed**. Revisions should create a new fixture version with a new hash and a description of the changes.

Future evaluations should include new questions written independently of the current search output, documents from a later collection period, and realistic ambiguous or unsupported requests. The initial scope probes are deliberately small diagnostics and do not establish robust semantic abstention.
