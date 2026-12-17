# Federal Policy Evidence Assistant — working version and dashboard redesign

Prepared for Joe B. Williams • December 17, 2026

## Outcome

The first version is built and tested. It fetched real Federal Register data, created a searchable source-linked dashboard, exposed a local read-only search API, and completed a frozen retrieval pilot. Public GitHub creation and daily activation await explicit approval.

The application requires no paid language-model API and no Federal Register API key. Its proposed public deployment uses standard GitHub Actions and GitHub Pages within free-service limits.

## What is delivered

- Complete Python package, with a command-line interface and local JSON API.
- Keyless Federal Register collection, date boundaries, deduplication, bounded retries, source validation, text parsing, paragraph identifiers, and source hashes.
- A self-contained HTML dashboard with search, agency/topic/type/date filters, source excerpts, official PDF links, full-passage viewing, CSV export, evaluation results, and run history.
- Three retrieval methods: BM25, TF-IDF cosine similarity, and latent semantic analysis (LSA).
- A fixed real-source evaluation corpus, 25 source-annotated queries, per-query results, and a human-review worksheet.
- CI and daily refresh/deployment workflows, deployment instructions, operational notes, and an explicit roadmap.

## Live data and actual execution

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

The workflow review checked YAML and embedded shell syntax and simulated initial data-branch creation, a later fast-forward update, and rejection of a conflicting external branch change. Remote GitHub execution has not occurred.

## Dashboard design revision

The dashboard now uses an editorial research-desk presentation: deep navy navigation, a restrained rust accent, serif headings, a prominent evidence search, and full-width document rows with publication-date rails. A compact bar and adjacent counts show the real document-type distribution. Retrieval methods appear in a comparison table, and collection provenance remains a dedicated view.

Phone layouts use a horizontal masthead, full-width headings, and collapsible filters. Source abstracts are preferred when browsing without a query and labeled as such; queried evidence still uses the same passage selection and BM25 ranking. The sort description now follows the actual selected order, tab changes return to the top, and per-document text-cap labels remain visible on small screens.

The source corpus, frozen relevance judgments, retrieval algorithm, and benchmark scores were not changed by the visual revision. The redesign adds no external font, script, analytics, model API, or hosting dependency. Publication remains pending the user's design review and explicit approval.

## Automation and publication status

The daily workflow is configured for **14:17 UTC** — **9:17 a.m. Eastern Standard Time / 10:17 a.m. Eastern Daylight Time**. It validates the frozen pilot, restores compact prior state, retrieves live data, builds the dashboard, saves state to a dedicated data branch, and deploys through GitHub Pages.

A failed collection does not silently substitute seed data or publish a stale rebuild as a successful refresh. Source collection times and dashboard build times are distinct. The local API freezes its HTML and search index on the same corpus and must be restarted after a refresh/rebuild.

**No public repository has been created, no GitHub Pages site has been published, and no remote daily schedule has been activated.** Automatic approval review rejected the attempted repository-creation click because the user had not explicitly approved the exact public name and visibility.

The prepared publication target is **DrWilliams1/federal-policy-evidence-assistant**, **public**. The remaining approval should cover creating that repository, publishing its dashboard on GitHub Pages, and enabling the daily refresh. The signed-in GitHub setup page is preserved with the project name and description entered.

A week of operational reliability remains a future observation. Two successful local collections and a configured daily workflow do not establish seven successful scheduled runs.

## Use the project now

Open the standalone HTML file to inspect the saved snapshot without installing anything. To reproduce the experiment or run the API, extract the project ZIP, install Python 3.11 or later, and follow the README. The initial run used Python 3.12 with dependencies pinned in requirements-lock.txt.

The project includes a frozen corpus for offline reproduction. A deliberate refresh command collects current data. The runtime search does not read gold evaluation labels.

## Next steps after approval

1. Create the proposed public repository and commit the reviewed project.
2. Set GitHub Pages to use GitHub Actions.
3. Run CI and trigger the first live refresh/deployment manually.
4. Verify the public dashboard and the scheduled workflow state.
5. Observe seven actual daily runs and review the relevance judgments independently.

## Official source and platform references

- Federal Register API: https://www.federalregister.gov/developers/documentation/api/v1
- GitHub Actions billing: https://docs.github.com/en/actions/concepts/billing-and-usage
- Scheduled workflow behavior: https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule
- GitHub Pages: https://docs.github.com/en/pages/getting-started-with-github-pages

FederalRegister.gov's web rendition is informational. Linked official PDFs support source verification; document type, publication date, and a retrieved passage alone do not determine legal applicability.
