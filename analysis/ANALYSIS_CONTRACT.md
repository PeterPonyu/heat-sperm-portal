# Definitions

Codes and model descriptions used by `scripts/build_aggregates.py` for the aggregate JSON.

## Outcomes

| Code | Label | Unit | Stage |
| --- | --- | --- | --- |
| `volume` | Semen volume | mL | pre-freezing |
| `sc_pre` | Sperm concentration, pre-freezing | 10^6/mL | pre-freezing |
| `tsc` | Total sperm count | 10^6 per ejaculate | pre-freezing |
| `pr_pre` | Progressive motility, pre-freezing | % of spermatozoa | pre-freezing |
| `np_pre` | Non-progressive motility, pre-freezing | % of spermatozoa | pre-freezing |
| `im_pre` | Immotile fraction, pre-freezing | % of spermatozoa | pre-freezing |
| `sc_post` | Sperm concentration, post-thaw | 10^6/mL | post-thaw |
| `pr_post` | Progressive motility, post-thaw | % of spermatozoa | post-thaw |
| `np_post` | Non-progressive motility, post-thaw | % of spermatozoa | post-thaw |
| `im_post` | Immotile fraction, post-thaw | % of spermatozoa | post-thaw |
| `survival_post` | Post-thaw survival rate | % | post-thaw |

## Windows

Days before ejaculation, inclusive.

| Code | Label | Phase | Days |
| --- | --- | --- | --- |
| `w0_90` | 0-90 d before ejaculation | Full spermatogenic window | 0–90 |
| `w70_90` | 70-90 d before ejaculation | Spermatogonial proliferation | 70–90 |
| `w15_69` | 15-69 d before ejaculation | Meiosis and spermiogenesis | 15–69 |
| `w0_9` | 0-9 d before ejaculation | Epididymal transit | 0–9 |
| `w10_14` | 10-14 d before ejaculation | Late epididymal | 10–14 |

## Exposure metrics

| Code | Label | Contrast | Kind |
| --- | --- | --- | --- |
| `tmax` | Window mean daily maximum temperature | per +1 °C | continuous |
| `anyhw3` | Any heatwave (≥3 consecutive days Tmax ≥35 °C) | exposed vs unexposed | binary |
| `hwp95` | Any heatwave (≥3 consecutive days Tmax ≥ warm-season 95th percentile) | exposed vs unexposed | binary |
| `ht30` / `ht32` / `ht35` | Days with Tmax at the named threshold | per +1 day | count |
| `htp90` / `htp95` | Days with Tmax at the named percentile | per +1 day | count |
| `hw2` / `hw3` / `hw4` | Heatwave days at the named duration, Tmax ≥35 °C | per +1 day | count |
| `ht35_w0_90` / `ht32_w0_90` / `ht30_w0_90` | Days at threshold in the 0–90 d window | per +10 days | count |

## Main analysis

Thirteen cohort–outcome combinations × four windows × three exposure metrics = **156 tests** (Wuhan and Chongqing).

Model text in `models.m1` of `exposure_response.json`:

> Ordinary least squares on the within-cohort standardised outcome, with donor-level cluster-robust standard errors; covariates: donor age, abstinence days, season (categorical) and centred calendar year. Benjamini–Hochberg FDR across the 156-test two-cohort confirmatory family.

Coefficients are in within-cohort SD units. Values in native units are given for the rows of `tableSY_native_unit_effects.csv`.

## Sample definitions

Each count states its definition:

1. Harmonised source table, all records (`cohort_aggregate.json`), number of samples.
2. Locked complete-parameter analysis sample (`SX_SY_provenance.json`).
3. Confirmatory model sample (maximum *n* in the 156-test family).

Wenzhou and Xiamen are supplementary. Xiamen has weather data only.

## Sensitivity families

Codes in `sensitivity.json` → `families`:

- `threshold_variant`, `duration_variant`
- `pollutant_adjustment`
- `humidity_adjustment`
- `covariate_adjustment`
- `pandemic_exclusion`
- `analysis_sample_variant` (earlier sample)

Sensitivity analyses are separate from the 156 tests of the main analysis; *q* values are given where the source file has them.

## Interaction tests

Two sets: the cohort-by-exposure interaction file and the supplementary interaction table (slopes per city, per +10 hot days).

## Provenance

The script and the input tables of each figure are listed in `results/aggregate_source/provenance_manifest.json`.
