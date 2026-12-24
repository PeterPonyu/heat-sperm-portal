# Data policy

This repository contains aggregate statistics on heat exposure and semen quality: grouped counts, model estimates and
weather summaries of cities. Donor-level records stay on the analysis host. They are not part of this repository, its
workflow artifacts or its website.

`scripts/remote_summarise.py` runs on the analysis host and writes grouped statistics (counts, medians, quartiles) without
rows, keys or free text.

## Contents

- Aggregate JSON in `results/json/` and `web/public/data/`
- Grouped summaries and model output in `results/aggregate_source/`
- Scripts, format notes and the website

Each JSON file states its `data_status`: `verified` (built from an aggregate source) or `placeholder` (format only).

## Excluded files

- Donor-level tables, clinic workbooks and other files that can be linked to a person
- Spreadsheets (`*.xlsx`, `*.xls`, `*.xlsm`, `*.xlsb`)
- `spermdata/`, `data/raw/`, `raw_data/`, `harmonized_donor_samples.csv`, `harmonized_*_clinical.csv`, `donor_exposure*`,
  `xiamen_exposure*`
- Single-cell and matrix containers (`.h5ad`, `.h5`, `.loom`, `.rds`, `.RData`)
- Keys and credentials

`.gitignore` excludes these paths. `scripts/check-no-pii.sh` checks paths, contents and table sizes before each commit and in
the workflow, and stops when it finds one of them.

## Website

The workflow writes the pages with `scripts/build_site.py` and publishes `web/out`: HTML and the JSON files of
`web/public/data/`.
