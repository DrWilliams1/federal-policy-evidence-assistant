# Federal Policy Evidence Assistant

**[Open the live dashboard](https://drwilliams1.github.io/federal-policy-evidence-assistant/)** · [Daily refresh workflow](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/workflows/refresh.yml)

A working public-data engineering project by **Joe B. Williams**. It collects Federal Register documents, preserves source evidence, searches a dated collection, and compares three retrieval methods on a reproducible pilot.

**Research question:** How reliably can a small, automatically refreshed system retrieve source material about AI governance, automated decisions, and AI procurement?

The project uses the free, keyless [Federal Register API](https://www.federalregister.gov/developers/documentation/api/v1). It requires no paid AI API or model download. The first version returns source excerpts. It does not generate legal conclusions.

## What works

- Real API ingestion with explicit date windows, bounded collection size, topic-balanced selection, timeouts, retries, schema checks, and deduplication.
- Source titles, publication types, agency labels, publication dates, official PDF links, paragraph identifiers, and content hashes.
- An offline-capable dashboard with BM25 search, agency/topic/type/date filters, source passages, CSV export, evaluation results, and collection history.
- A local read-only search API and command-line search supporting **BM25**, **TF-IDF cosine similarity**, and **latent semantic analysis (LSA)**.
- A frozen retrieval pilot with actual source evidence, per-question rankings, corpus and fixture hashes, and explicit judgment limitations.
- Unit tests covering failed ingestion, duplicate prevention, cache reuse, retrieval behavior, source handling, and safe HTML generation.
- A daily GitHub Actions workflow, a separate state branch, and GitHub Pages deployment.

## Dashboard design

The dashboard uses an editorial policy-research layout with navy navigation, large serif headings, a prominent evidence search, date-led document rows, a source-type distribution, and a comparison table for retrieval results. It adapts to phone-width screens with collapsible filters and readable source passages. The entire dashboard remains a standalone HTML file with no external fonts or scripts.

## First working run

The initial collection was retrieved from the live Federal Register API on **December 17, 2026**. It contains **90 unique documents**. Source body text was successfully retrieved for all 90; **40 long documents were capped at 160,000 normalized characters**. The dashboard and metadata identify this limitation. The collection is a bounded sample, not an exhaustive policy index.

The three source searches returned 321, 5, and 39 matches respectively within the configured year. The first page of each query supplied 119 distinct candidates; topic-balanced selection retained 90. Matching a discovery query is not a judgment that a document principally concerns AI.

The first published cloud run completed successfully and collected **120 documents**, with source bodies fetched for all 120 and 49 retained texts capped. This refreshed collection is separate from the unchanged 90-document evaluation corpus. [Verified first deployment](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/runs/50180349321).

See [the run report](reports/PROJECT_STATUS.md) for measured results and activation status, [the evaluation design](evaluation/README.md), and [the frozen retrieval report](reports/BASELINE_EVALUATION.md).

## Quick start

Requires Python 3.11 or later. Python 3.12 and the versions in `requirements-lock.txt` were used for the initial pilot.

```bash
python -m venv .venv
```

Activate the environment:

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Install and reproduce the offline pilot:

```bash
python -m pip install -c requirements-lock.txt -e .
python -m unittest discover -s tests -v
python -m federal_policy evaluate --data data/seed/documents.json --output reports/evaluation
python -m federal_policy build --data data/seed/documents.json --output site
python -m federal_policy serve --data data/seed/documents.json --site site
```

Open `http://127.0.0.1:8000/`. The generated `site/index.html` also opens directly as a standalone file. It contains the data and search index and makes no runtime network requests.

Fetch current documents explicitly:

```bash
python -m federal_policy refresh --lookback-days 365 --max-documents 120 --output data
python -m federal_policy build --data data/documents.json --output site
python -m federal_policy serve --data data/documents.json --site site
```

Stop and restart the local server after refreshing and rebuilding: it freezes the dashboard and API on the same snapshot for consistency.

Search a saved collection:

```bash
python -m federal_policy search "deepfake forensic evidence" --data data/seed/documents.json
python -m federal_policy search "AI procurement oversight" --data data/seed/documents.json --method lsa
```

The local JSON endpoint is `/api/search?q=deepfake%20forensic%20evidence&method=bm25&limit=5`. `/api/status` returns the active snapshot metadata. The local server binds to `127.0.0.1` by default.

## Methods and evaluation

| Method | What it does | Scope of claim |
| --- | --- | --- |
| BM25 | Ranks documents by query-term frequency, term rarity, and document length | Transparent lexical baseline; used by the public dashboard |
| TF-IDF | Fits a sparse term-weighted document representation and ranks by cosine similarity | Unsupervised text representation fitted to this collection |
| LSA | Fits a truncated singular-value decomposition of TF-IDF, with up to 64 dimensions | Unsupervised low-rank text model; not a pretrained language model |

All methods use the same text, stopword list, and a lexical-overlap guard. Title text is weighted three times, abstract text twice, and retained body passages once. LSA uses random seed 42. These choices were set before inspecting the pilot scores. No gold labels are read by runtime retrieval.

Evaluation measures hit@5, judged-set recall@5, and MRR@5 on answerable questions, and reports out-of-scope query behavior separately. Labels and questions are **AI-authored pilot judgments**, written after reading the sampled documents and frozen before scoring. They have not received independent human relevance review. They are not comprehensive judgments of every relevant source. A present reference-corpus hash mismatch stops evaluation.

An out-of-scope question can still return lexical matches. The application returns records and passages for review; a nonempty match is not a claim that the question is answered. A source title match with no matching passage is labeled explicitly.

## Daily operation and cost

The refresh workflow is enabled and configured for **14:17 UTC daily** (09:17 EST / 10:17 EDT). It retrieves current data, checks the frozen benchmark, generates the dashboard, preserves compact state on the `data` branch, and deploys to GitHub Pages. It also supports a manual run.

This repository uses **GitHub Actions** as its Pages source. The first manual refresh and deployment passed, and the daily workflow is active. Follow [deployment](docs/DEPLOYMENT.md) when reproducing the setup and [operations](docs/OPERATIONS.md) for maintenance. The run report distinguishes the completed manual run from future scheduled runs.

The intended cost is **$0 in recurring service charges for a modest public portfolio project**, using the keyless public API, standard public-repository Actions runners, and GitHub Pages within applicable limits. There is no LLM billing path in this implementation. A local run consumes local computing resources. Source/provider availability and free-service terms can change.

Official platform references:

- [GitHub Actions billing and usage](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [Scheduled workflow behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule)
- [GitHub Pages availability](https://docs.github.com/en/pages/getting-started-with-github-pages)

## Data integrity and limits

- The first page of each configured search is sampled; `reported_matches`, `downloaded_candidates`, `selection_capped`, and date boundaries are recorded. Old documents may leave the live sample.
- Full-text bodies are refreshed when metadata changes or after seven days. Individual body failures are labeled `metadata_only`; search failures leave the previous successful snapshot intact and fail the job.
- Long source text is capped and explicitly marked. Relevant language later in a long document may be absent.
- Topics are **discovery-query memberships**, not trained classifier predictions or legal categories.
- Source type is preserved. Publication date, effective date, and comment deadlines are distinct. Publication alone does not determine whether a requirement applies to a particular person or organization.
- FederalRegister.gov describes its XML rendition as informational and links to the official GovInfo PDF. Verify source interpretation against that edition and subsequent developments.
- BM25 and cosine scores are ranking signals, not calibrated confidence or legal correctness probabilities.
- The system does not claim seven days of observed reliability until seven actual scheduled runs have been recorded.

## Project layout

| Location | Purpose |
| --- | --- |
| `src/federal_policy/` | HTTP client, collection pipeline, text processing, retrieval, evaluation, dashboard builder, and local API |
| `web/template.html` | Self-contained dashboard template |
| `data/seed/documents.json` | Fixed real-source corpus for offline evaluation |
| `evaluation/queries.json` | Fixed questions and source-supported relevance judgments |
| `tests/` | Focused behavioral tests |
| `.github/workflows/` | CI and daily refresh/deployment |
| `docs/` | Methods, deployment, operation, and AI-assistance notes |
| `reports/` | Initial results and run evidence |

Original project code is MIT licensed. Source material retains its attribution and applicable terms.

