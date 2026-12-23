# Heat-exposure / cryopreserved donor-sperm aggregate tables

Aggregate tables from a heat-exposure semen-quality analysis of cryopreserved donor sperm. Individual-level records are not stored here and are not served by the site.

The pages show the numbers in `web/public/data/*.json`.

## Privacy

Donor-level data never leave the analysis host. See [DATA_POLICY.md](DATA_POLICY.md).

Do not add `spermdata/`, workbooks, or donor-linked CSVs. `scripts/check-no-pii.sh` must pass in `--staged`, `--tracked`, and `--worktree` modes before a commit is considered clean.

## Layout

| Path | Role |
| --- | --- |
| `results/aggregate_source/` | Grouped summaries and model output copied from the analysis host |
| `results/json/` | Canonical aggregate JSON |
| `web/public/data/` | Same JSON, served by the static site |
| `scripts/build_aggregates.py` | Rebuilds JSON from `results/aggregate_source/` |
| `scripts/remote_summarise.py` | Host-side reducer (run where the individual records are kept) |
| `analysis/ANALYSIS_CONTRACT.md` | Outcome, window, exposure, and model contract |
| `schema/README.md` | JSON envelope |
| `web/` | Next.js static-export viewer |

## Rebuild aggregates

```bash
python3 scripts/build_aggregates.py          # write results/json and web/public/data
python3 scripts/build_aggregates.py --check  # fail if committed JSON is stale
```

`provenance_manifest` lists the script and the input tables of each figure.

## Web viewer

```bash
cd web
npm ci
npm run typecheck
npm run build          # writes web/out (static export)
```

`npm run dev` serves the App Router locally. Production viewing uses the export:

```bash
python3 -m http.server --directory web/out 4173
```

The site reads only `public/data/*.json` (copied into `out/data/` at build). It does not query an analysis host.

## GitHub Pages

`.github/workflows/pages.yml` builds the static export on push / pull request / `workflow_dispatch`. Only `web/out` is uploaded.

`.github/workflows/ci.yml` runs the same checks.
