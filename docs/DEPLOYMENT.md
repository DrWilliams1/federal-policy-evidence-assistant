# Deployment and activation

The repository contains a runnable local project, an offline validation workflow,
and a daily live-data workflow. Workflow files are a configuration; a schedule is
active only after they are pushed to a GitHub repository's default branch and
GitHub Actions is enabled. A Pages URL is live only after a successful deployment.

## Local use

From the project directory, use Python 3.12:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -e .
python -m unittest discover -s tests -v
python -m federal_policy evaluate --data data/seed/documents.json --output reports/evaluation
python -m federal_policy build --data data/seed/documents.json --output site
python -m http.server 8000 --directory site
```

Open `http://localhost:8000`. The seed preview is a dated corpus snapshot. It must
retain its recorded collection timestamp and must not be represented as a live
refresh.

For a new API collection and rebuild:

```bash
python -m federal_policy refresh --lookback-days 365 --max-documents 120 --output data
python -m federal_policy build --data data/documents.json --output site
```

The Federal Register API does not require an API key. The project does not need a
hosted language model, payment card, or external database for this workflow.
See the [official Federal Register API documentation](https://www.federalregister.gov/developers/documentation/api/v1).

## GitHub activation

1. Create a public repository and push this project to its `main` branch. Preserve
   the `.github/workflows` directory and the frozen evaluation corpus.
2. In **Settings → Pages**, choose **GitHub Actions** as the build and deployment
   source. The workflow checks this setting; it does not obtain administration
   access or create Pages configuration automatically.
3. Ensure Actions is enabled. The refresh job requests permission to write the
   dedicated `data` branch. Any repository or organization rules that restrict
   branch creation must allow that branch. No personal access token is required.
4. Open **Actions → Refresh policy evidence and publish dashboard → Run workflow**
   and select the default branch.
5. Verify that both `refresh` and `deploy` succeed. Open the URL from the deployment
   job or **Settings → Pages**, then check the displayed data timestamp and document
   count. Record that URL and the successful run URL as deployment evidence.

The default workflow runs at **14:17 UTC daily**, which is **9:17 a.m. Eastern
Standard Time / 10:17 a.m. Eastern Daylight Time**. It intentionally uses a fixed
UTC schedule. If a constant Eastern clock time is required, change the schedule
using GitHub's currently documented timezone-aware syntax or maintain the UTC
offset seasonally. Do not label the existing cron entry as 9:17 a.m. year-round.

GitHub documents that scheduled jobs can be delayed, can be dropped under high
load, run from the default branch, and are disabled in public repositories after
60 days without repository activity. See
[scheduled workflow behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule).

## Free hosting boundaries

Standard GitHub-hosted Actions runners are free for public repositories, and
GitHub Pages is available for public repositories on GitHub Free. Keep this small
portfolio workload within the service's limits and review current terms before
scaling. Artifacts have short retention periods. This repository's workflow does
not use larger runners, paid model inference, or paid storage services.

- [Actions billing](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [GitHub Pages availability](https://docs.github.com/en/pages/getting-started-with-github-pages)
- [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits)

Pages serves the generated static dashboard. It does not host a persistent Python
server. The dashboard's local search runs in the browser over the published
snapshot; the daily Python workflow refreshes that snapshot. A separate live
Python API is a different hosting decision.

## Workflow permissions and state

The offline CI workflow requests only `contents: read` and never publishes a site.
The refresh job requests `contents: write` solely for a non-force push to `data`,
and `pages: read` to verify Pages configuration. The deploy job requests only
`pages: write` and `id-token: write`. Live refresh cannot run from a non-default
branch through the manual trigger.

The `data` branch contains the latest compact corpus and state. It contains no
workflow file. Changes there do not match the CI workflow's `main` push filter and
do not recursively trigger the refresh workflow. A linked Git worktree preserves
the source checkout and uses checkout's repository-scoped credentials. Source code
and the frozen evaluation set remain on `main`.

Current state is bounded by the document limit and the application's run-history
retention; Git commit history still grows normally. Raw API responses are not
copied to the state branch. Monitor repository size as the project grows.

## Verified action versions

These explicit release tags were checked against the official action repositories
and their `action.yml` files on December 17, 2026:

| Action | Release |
| --- | --- |
| [actions/checkout](https://github.com/actions/checkout/releases/tag/v7.0.1) | `v7.0.1` |
| [actions/setup-python](https://github.com/actions/setup-python/releases/tag/v7.1.0) | `v7.1.0` |
| [actions/configure-pages](https://github.com/actions/configure-pages/releases/tag/v6.0.0) | `v6.0.0` |
| [actions/upload-pages-artifact](https://github.com/actions/upload-pages-artifact/releases/tag/v5.0.1) | `v5.0.1` |
| [actions/deploy-pages](https://github.com/actions/deploy-pages/releases/tag/v5.0.1) | `v5.0.1` |
| [actions/upload-artifact](https://github.com/actions/upload-artifact/releases/tag/v7.0.2) | `v7.0.2` |

The workflow uses version tags, not immutable commit pins. Update them deliberately
when upstream compatibility or security fixes require a change.

