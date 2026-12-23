# Heat and donor sperm

Group statistics from a study of heat and the quality of donor sperm in Wuhan and Chongqing, and the pages that show them:
<https://peterponyu.github.io/heat-sperm-portal/>. Records of single donors are neither in this repository nor on the site.

The pages show the numbers in `web/public/data/*.json` and no others. Research of Zeyu Fu, not yet published; the pages ask search engines not to index them.

## Privacy

Donor-level data never leave the analysis host. See [DATA_POLICY.md](DATA_POLICY.md).

Do not add `spermdata/`, workbooks, or donor-linked CSVs. `scripts/check-no-pii.sh` must pass in `--staged`, `--tracked`, and `--worktree` modes before a commit is considered clean.

## Layout

| Path | What it holds |
| --- | --- |
| `results/aggregate_source/` | Grouped summaries and model output copied from the analysis host |
| `results/json/` | The aggregate JSON files |
| `web/public/data/` | The same files, shown and served by the site |
| `scripts/build_aggregates.py` | Rebuilds JSON from `results/aggregate_source/` |
| `scripts/remote_summarise.py` | Host-side reducer (run where the individual records are kept) |
| `analysis/ANALYSIS_CONTRACT.md` | Outcome, window, exposure, and model contract |
| `schema/README.md` | JSON envelope |
| `web/src/` | Styles, script, fonts, icon and preview picture of the site |
| `scripts/build_site.py` | Writes the pages to `web/out/` |
| `scripts/check_site.py` | Checks the written pages: links, `noindex`, and that every number stands in the JSON files |

## Rebuild aggregates

```bash
python3 scripts/build_aggregates.py          # write results/json and web/public/data
python3 scripts/build_aggregates.py --check  # fail if committed JSON is stale
```

`provenance_manifest` lists the script and the input tables of each figure.

## Rebuild the site

Only Python 3 is needed; there is nothing to install.

```bash
python3 scripts/build_site.py                      # writes web/out
python3 scripts/check_site.py
python3 -m http.server --directory web/out 4173    # look at it on http://localhost:4173
```

`SITE_BASE_PATH=/heat-sperm-portal` sets the path under which the site is served; only the page for unknown addresses needs it.

The first page draws its chart from numbers written into the page. Without JavaScript every page still shows all its numbers.

The typefaces are subsets of Inria Sans and Inria Serif under the names Day Sans and Day Serif; licence in `web/src/fonts/LICENSE.txt`.

## GitHub Pages

`.github/workflows/pages.yml` runs the checks, writes the pages and, when the repository variable `ENABLE_PAGES` is `true`, publishes `web/out`.

`.github/workflows/ci.yml` runs the same checks.
