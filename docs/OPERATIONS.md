# Operations and evidence of automation

## A daily run

The refresh workflow validates the code against the frozen seed corpus, restores
the previous successful collection, fetches current Federal Register data,
builds a new dashboard, uploads its artifact, saves compact successful state, and
deploys the generated site. Runs are serialized. No scheduled run requires the
owner's laptop to be online.

The state branch preserves these files when present:

- `data/documents.json`: current normalized document collection.
- `data/state.json`: ingestion metadata and last successful refresh.
- `reports/run-history.json`: compact run records produced by the application.

Only those allowlisted files are staged for the state commit. Raw API responses,
temporary files, environment variables, and local development files are not
copied to the state branch. Live API data and the fixed evaluation dataset are
separate: the frozen corpus supports reproducible comparisons, while the live
corpus supports current searches.

## Failure behavior

| Failure | Expected behavior | First check |
| --- | --- | --- |
| API timeout, blocked request, or invalid response | Live refresh exits with an error; the workflow stops before state persistence and deployment | Refresh logs and provider availability |
| Unit test or evaluation execution failure | No API refresh or deployment takes place | Failed assertion or malformed evaluation fixture |
| Dashboard build failure | Previous public site remains; state branch is not updated | Build error and input schema |
| State push conflict or restricted branch | The non-force push fails; deployment does not proceed | `data` branch changes and repository rules |
| Pages deployment failure | The previously deployed site remains; ingestion state may already have advanced | Pages settings and deploy job logs |
| Schedule missing or disabled | Existing site retains its last data timestamp | Actions status, default-branch workflow, inactivity policy |

There is no automatic substitution of seed data after a failed live refresh. A
previously published site can remain accessible while its data grows older.
Use its collection timestamp and the Actions run result to assess freshness.
Rebuilding an old snapshot does not establish a new successful API fetch.

The workflow retains diagnostic reports for seven days and the Pages handoff
artifact for one day. CI previews are also retained for seven days. Workflow logs
are subject to the repository's own retention policy. Required long-term evidence
should be saved deliberately before it expires.

## What counts as a successful automation demonstration

Keep links to seven completed daily scheduled runs and record:

1. Workflow run ID, trigger (`schedule` versus `workflow_dispatch`), and UTC time.
2. Source retrieval time and actual publication-date range returned.
3. Number of documents and available full-text passages.
4. Changes relative to the previous snapshot, including zero-change runs.
5. Evaluation version and metrics from the frozen corpus.
6. The associated successful Pages deployment.

A local test, a manual workflow run, and a scheduled run demonstrate different
things. Report each using its actual trigger. Do not describe one manual run as a
week of uninterrupted operation, or treat successful retrieval as proof of broad
legal or policy completeness.

## Data interpretation

The system is a scoped evidence search tool. Publication type, publication date,
comment deadlines, effective dates, and agency names remain separate fields when
available. A proposed rule is not a final rule. An apparent keyword match is not a
finding that a legal obligation applies to an organization.

FederalRegister.gov's XML presentation is an informational rendition; retain the
source record and official PDF link for verification. See the
[Federal Register documentation and legal status notice](https://www.federalregister.gov/developers/documentation/api/v1).

Scope and document caps can omit relevant records. Historical documents may be
revised or superseded. Explain these limits in any portfolio demonstration and
evaluate retrieval against explicit relevance judgments. The initial AI-authored
pilot judgments require independent human review before being described as a
validated benchmark.

## Routine maintenance

Review failures and stale timestamps, inspect a few evidence links, and check
whether the selected topics still retrieve useful records. Review dependency and
action updates before applying them. When changing retrieval parameters, compare
against the frozen evaluation first and report both improvements and regressions.
Create a new evaluation version when relevance judgments or the test corpus
change; do not silently overwrite the benchmark to improve a score.

If the repository moves or its default branch changes, update the CI branch filter
and verify the Pages deployment environment. To pause daily refreshes, disable the
refresh workflow in GitHub Actions. The last published dashboard will remain
available with its existing timestamp.
