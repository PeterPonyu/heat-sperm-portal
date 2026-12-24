# Heat exposure and donor semen quality

Aggregate statistics on ambient heat and donor semen quality in Wuhan and Chongqing, and the website that presents them:
<https://peterponyu.github.io/heat-sperm-portal/>

The website shows the values of `web/public/data/*.json`. The repository contains aggregate statistics only; see
[DATA_POLICY.md](DATA_POLICY.md).

## Contents

| Path | Content |
| --- | --- |
| `results/aggregate_source/` | Grouped summaries and model output |
| `results/json/` | Aggregate JSON files |
| `web/public/data/` | Copy of the JSON files served by the website |
| `web/src/` | Styles, script, fonts, icon and preview picture |
| `analysis/ANALYSIS_CONTRACT.md` | Definitions of outcomes, periods, heat measures and models |
| `schema/README.md` | Format of the JSON files |
| `scripts/remote_summarise.py` | Calculation of the grouped statistics on the analysis host |
| `scripts/build_aggregates.py` | Aggregate JSON from `results/aggregate_source/` |
| `scripts/build_site.py` | Pages in `web/out/` |
| `scripts/check_site.py` | Checks of links, page metadata and numbers |

## Aggregate files

```bash
python3 scripts/build_aggregates.py          # writes results/json and web/public/data
python3 scripts/build_aggregates.py --check  # compares the files with a new build
```

## Website

The pages require Python 3 only.

```bash
python3 scripts/build_site.py                      # writes web/out
python3 scripts/check_site.py
python3 -m http.server --directory web/out 4173    # http://localhost:4173
```

`SITE_BASE_PATH=/heat-sperm-portal` sets the path of the website for the error page. `.github/workflows/pages.yml` checks,
builds and publishes the pages; `.github/workflows/ci.yml` runs the same checks.

Before a commit, `scripts/check-no-pii.sh` runs with `--staged`, `--tracked` or `--worktree`; `scripts/install-hooks.sh`
installs it as a commit hook.

The fonts are subsets of Inria Sans and Inria Serif, named Day Sans and Day Serif (`web/src/fonts/LICENSE.txt`).
