# Federal Policy Evidence Assistant — published dashboard and execution report

Prepared for Joe B. Williams • December 17, 2026

## Outcome

The redesigned dashboard is public at **[Federal Policy Evidence Assistant](https://drwilliams1.github.io/federal-policy-evidence-assistant/)**, with its source in **[DrWilliams1/federal-policy-evidence-assistant](https://github.com/DrWilliams1/federal-policy-evidence-assistant)**. The first cloud refresh and GitHub Pages deployment completed successfully. The published snapshot contains **120 Federal Register documents**; the separate, frozen retrieval pilot remains based on 90 documents and 25 questions.

The application requires no paid language-model API and no Federal Register API key. Its public deployment uses standard GitHub Actions and GitHub Pages within free-service limits.

## What is delivered

- Complete Python package, with a command-line interface and local JSON API.
- Keyless Federal Register collection, date boundaries, deduplication, bounded retries, source validation, text parsing, paragraph identifiers, and source hashes.
- A self-contained HTML dashboard with search, agency/topic/type/date filters, source excerpts, official PDF links, full-passage viewing, CSV export, evaluation results, and run history.
- Three retrieval methods: BM25, TF-IDF cosine similarity, and latent semantic analysis (LSA).
- A fixed real-source evaluation corpus, 25 source-annotated queries, per-query results, and a human-review worksheet.
- CI and daily refresh/deployment workflows, deployment instructions, operational notes, and an explicit roadmap.

## Initial local collection and execution

| Item | Verified result |
| --- | --- |
| Unique collected documents | 90 |
| Full-text body acquisition | 90 of 90 |
| Long documents with retained text capped | 40 |
| Text cap | 160,000 normalized characters per document |
| Discovery searches | 3 |
| Distinct candidates from downloaded search pages | 119 |
| Search window | December 17, 2025 through December 17, 2026, inclusive |
| Successful local live collection runs | 2 |
| Newly added documents on the second run | 0 |
| Changed records on the second run | 0 |
| Initial network requests | 93 |
| Second-run network requests | 3; recent body content reused |
| Paid model API calls | 0 |

The searches focus on artificial intelligence, automated decisions, and AI procurement. The system deliberately records that these are discovery-query memberships, not learned classifications. A match can be incidental to a document's main purpose. Results are sampled from the newest page of each search, with topic-balanced selection; this is not an exhaustive index.

The 40 long-text caps matter: relevant material near the end of those sources may be absent from the retained collection. The original source and official PDF remain linked. The data represent actual retrieved documents, not synthetic case records. Unit tests use explicitly synthetic records to exercise controlled failure cases.

## First published cloud run

The [first refresh and deployment](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/runs/50180349321) ran manually through the permanent daily workflow on the approved main-branch source. Both the collection/build job and the Pages deployment job succeeded. The pipeline's successful source collection time is **2026-12-17 23:12:22 UTC**; deployment completed by **23:13:04 UTC**.

| Item | Verified cloud result |
| --- | --- |
| Unique collected documents | 120 |
| Source bodies fetched | 120 of 120 |
| Metadata-only records | 0 |
| Long texts capped at 160,000 normalized characters | 49 |
| Discovery searches | 3 |
| Distinct downloaded candidates | 128 |
| API requests | 123 |
| Collection window | December 17, 2025 through December 17, 2026 |
| State persistence | Dedicated data branch updated successfully |
| Completed cloud collection runs at publication | 1, manually triggered |
| Successful scheduled runs observed at publication | 0; cron enabled for future runs |

The public page was opened in Chrome. The **deepfake forensic evidence** example returned 63 candidate matches, with **Forensic Practices in Deepfake Detection (2026-25733)** first. The evaluation and collection-history views displayed their expected content. No application-origin console errors were observed; browser-extension messages were excluded. The dashboard identifies the frozen pilot as 90 documents and 25 questions, separately from the refreshed 120-document collection.

The first and last publication dates visible in the dashboard describe the retained records; they need not equal the API search-window boundaries. Source-body acquisition does not mean that all source text is retained: the 49 capped records remain labeled and link to the original source.

## Retrieval experiment

The fixture contains **20 answerable questions and five out-of-scope probes**, covering 19 distinct positively judged source documents. Questions and judgments were written by AI assistants after viewing the collection, then frozen before the first scores were inspected. Every positive judgment has a supporting excerpt and a matching source URL. No labels were changed after scoring.

| Method | Hit@5 | Judged-set recall@5 | MRR@5 | Out-of-scope empty-result rate |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 100.0% | 96.67% | 0.9667 | 0% |
| TFIDF | 100.0% | 96.67% | 0.9667 | 0% |
| LSA | 100.0% | 96.67% | 0.9750 | 0% |

**Interpretation:** Every method retrieved at least one judged relevant document in its first five results for all 20 answerable questions. Judged-set recall is below 100% because some queries have several labeled relevant sources, and not all of those sources appeared in the first five.

MRR measures how near the top the first judged relevant result appears. LSA's small difference on this selected pilot is not evidence of general superiority. BM25 remains the public dashboard default for transparency and portability. TF-IDF and LSA can be exercised through the command line and local API.

**The five out-of-scope questions all returned matches under all three methods.** The system has not demonstrated semantic abstention. It presents candidate source evidence for review and does not generate an asserted answer. An empty result is possible when no query terms overlap, but that behavior is not proof that no relevant policy exists.

The pilot has not received independent human relevance review. It is a small, selected evaluation rather than a population-wide accuracy estimate, legal validation, or independent research benchmark. The included human-review worksheet is the next useful step for strengthening those claims.

## Verification

**24 automated unit tests passed.** They cover ingestion deduplication and cache reuse, preservation of the last successful collection after a source failure, metadata-only fallback labeling, source URL restrictions, XML entity handling, retry-delay limits, numerical retrieval/evaluation measures, altered-corpus rejection, fabricated-evidence rejection, title-only match handling, safe dashboard JSON embedding, separate source/build timestamps, and consistent API/dashboard snapshots.

Four local HTTP API checks passed against the real corpus: an expected deepfake source was returned, a zero-overlap query returned no results, an invalid method received HTTP 400, and status matched the selected corpus.

The real-data dashboard passed its initial DOM-based functional check with no JavaScript errors and the expected source ranked first. The redesigned dashboard was then visually inspected in Chrome through a local managed preview at a desktop layout width of 1,348 pixels and inside a 390-pixel phone-width frame. The phone layout was checked with filters collapsed and expanded, and no page-level horizontal overflow remained. Evidence search, source highlights, evaluation display, collection history, and navigation back to the top were observed. No application-origin console errors were recorded. This was responsive browser review, not testing on a physical phone or across all browser engines. Focused redesign regression evidence is saved in dashboard-redesign-functional-check.json; visual observations are saved in dashboard-redesign-visual-check.json. All 24 existing unit tests also passed after the revision. The focused interface check passed all 12 checks. Before/after BM25 comparison produced identical result identifiers, order, and scores across 28 queries and 2,187 scored results; the maximum score difference was zero.

The workflow review checked YAML and embedded shell syntax and simulated initial data-branch creation, a later fast-forward update, and rejection of a conflicting external branch change. Remote execution is now verified: the [validation run](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/runs/50180303787) passed, and the [first refresh/deployment](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/runs/50180349321) passed. The public source tree before the publication-report update matched all 43 approved files exactly, including their Git blob hashes and modes; the temporary import workflow was removed.

## Dashboard design revision

The dashboard now uses an editorial research-desk presentation: deep navy navigation, a restrained rust accent, serif headings, a prominent evidence search, and full-width document rows with publication-date rails. A compact bar and adjacent counts show the real document-type distribution. Retrieval methods appear in a comparison table, and collection provenance remains a dedicated view.

Phone layouts use a horizontal masthead, full-width headings, and collapsible filters. Source abstracts are preferred when browsing without a query and labeled as such; queried evidence still uses the same passage selection and BM25 ranking. The sort description now follows the actual selected order, tab changes return to the top, and per-document text-cap labels remain visible on small screens.

The source corpus, frozen relevance judgments, retrieval algorithm, and benchmark scores were not changed by the visual revision. The redesign adds no external font, script, analytics, model API, or hosting dependency. The user approved the redesigned dashboard, and that approved design is now publicly deployed.

## Automation and publication status

The daily workflow is enabled and configured for **14:17 UTC** — **9:17 a.m. Eastern Standard Time / 10:17 a.m. Eastern Daylight Time**. It validates the frozen pilot, restores compact prior state, retrieves live data, builds the dashboard, saves state to a dedicated data branch, and deploys through GitHub Pages.

A failed collection does not silently substitute seed data or publish a stale rebuild as a successful refresh. Source collection times and dashboard build times are distinct. The local API freezes its HTML and search index on the same corpus and must be restarted after a refresh/rebuild.

**Publication is complete.** The repository is public, Pages is configured for GitHub Actions, the first live site is verified, and the permanent refresh workflow reports **active**. [Open the live dashboard](https://drwilliams1.github.io/federal-policy-evidence-assistant/) or [inspect the workflow](https://github.com/DrWilliams1/federal-policy-evidence-assistant/actions/workflows/refresh.yml).

The first successful deployment was manually triggered. The daily cron is enabled; a scheduled event has not yet been observed. GitHub scheduling is best-effort, so 14:17 UTC is the configured time rather than an exact delivery guarantee.

A week of operational reliability remains a future observation. Two successful local collections and one successful cloud refresh do not establish seven successful scheduled runs.

## Use the project now

[Open the public dashboard](https://drwilliams1.github.io/federal-policy-evidence-assistant/) for the latest successful published snapshot. The updated standalone HTML and project ZIP also contain the first published 120-document snapshot and can be inspected without an online service. The frozen 90-document corpus remains unchanged for evaluation. To reproduce the experiment or run the API, extract the project ZIP, install Python 3.11 or later, and follow the README. The initial run used Python 3.12 with dependencies pinned in requirements-lock.txt.

The project includes a frozen corpus for offline reproduction. A deliberate refresh command collects current data. The runtime search does not read gold evaluation labels.

## Operational follow-up

1. Observe seven actual daily runs before making a week-long reliability claim.
2. Review the frozen relevance judgments independently using the included human-review worksheet.
3. Check collection freshness and workflow failures through the public run history and GitHub Actions records.

## Official source and platform references

- Federal Register API: https://www.federalregister.gov/developers/documentation/api/v1
- GitHub Actions billing: https://docs.github.com/en/actions/concepts/billing-and-usage
- Scheduled workflow behavior: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages

FederalRegister.gov's web rendition is informational. Linked official PDFs support source verification; document type, publication date, and a retrieved passage alone do not determine legal applicability.
