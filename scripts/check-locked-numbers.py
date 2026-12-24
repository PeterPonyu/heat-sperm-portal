#!/usr/bin/env python3
"""Compare selected values of the public aggregate JSON with reference values. Exits 1 on a mismatch."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "web" / "public" / "data"
SRC = ROOT / "results" / "aggregate_source"


def load(name: str) -> dict:
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def fail(msg: str) -> None:
    print(f"REFERENCE VALUE FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


def near(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= tol


def check_baseline(baseline: dict) -> None:
    rows = baseline["rows"]

    def one(cohort: str, outcome: str) -> dict:
        found = [r for r in rows if r["cohort"] == cohort and r["outcome"] == outcome]
        if len(found) != 1:
            fail(f"{cohort} {outcome}: expected 1 baseline row, got {len(found)}")
        return found[0]

    cq = one("Chongqing", "tsc")
    if cq["n"] != 8144:
        fail(f"Chongqing TSC n={cq['n']} (reference 8144)")
    if not near(float(cq["median"]), 339.76, 0.005):
        fail(f"Chongqing TSC overall median={cq['median']} (reference 339.76)")

    wh = one("Wuhan", "tsc")
    if wh["n"] != 17268:
        fail(f"Wuhan locked-sample TSC n={wh['n']} (reference 17268)")
    if not near(float(wh["sd"]), 86.60, 0.005):
        fail(f"Wuhan TSC SD={wh['sd']} (reference 86.60)")


def check_fdr(exposure: dict) -> None:
    rows = exposure["rows"]
    if len(rows) != 156:
        fail(f"confirmatory family size {len(rows)} (reference 156)")
    n_p = sum(1 for r in rows if r.get("p_below_0_05") is True)
    n_q = sum(1 for r in rows if r.get("fdr_significant") is True)
    if n_p != 70 or n_q != 62:
        fail(f"FDR counts P<0.05={n_p} q<0.05={n_q} (reference 70/62)")

    wuhan = [r for r in rows if r["cohort"] == "Wuhan"]
    pairs = {(r["n"], r["n_donors"]) for r in wuhan}
    if pairs != {(16621, 2688)}:
        fail(f"Wuhan confirmatory n pairs {sorted(pairs)} (reference 16621/2688)")

    cq = [r for r in rows if r["cohort"] == "Chongqing" and r["outcome"] == "tsc"]
    if not cq:
        fail("no Chongqing TSC exposure rows")
    ns = {r["n"] for r in cq}
    if 8144 not in ns and 8143 not in ns:
        fail(f"Chongqing TSC exposure n={ns} (expected 8143 or 8144)")


def check_cohorts(cohort: dict) -> None:
    by_city = {c["city"]: c for c in cohort["cohorts"]}
    wh = {s["sample_definition"]: s for s in by_city["Wuhan"]["samples"]}
    cq = {s["sample_definition"]: s for s in by_city["Chongqing"]["samples"]}

    locked_wh = wh["locked complete-parameter analysis sample"]
    if locked_wh["n_samples"] != 17268 or locked_wh["n_donors"] != 3675:
        fail(f"Wuhan locked complete-parameter {locked_wh} (reference 17268/3675)")

    conf_wh = wh["confirmatory exposure-response model sample (maximum n in family)"]
    if conf_wh["n_samples"] != 16621 or conf_wh["n_donors"] != 2688:
        fail(f"Wuhan confirmatory {conf_wh} (reference 16621/2688)")

    locked_cq = cq["locked complete-parameter analysis sample"]
    if locked_cq["n_samples"] != 8144:
        fail(f"Chongqing locked n={locked_cq['n_samples']} (reference 8144)")


def check_interaction(inter: dict, provenance: dict) -> None:
    sx = [r for r in inter["rows"] if r.get("test_set") == "supplementary interaction table"]
    if len(sx) != 24:
        fail(f"SX rows {len(sx)} (reference 24)")
    n_sig = sum(1 for r in sx if r.get("heterogeneous_at_0_05") is True)
    if n_sig != 17:
        fail(f"SX P<0.05 interactions {n_sig} (reference 17)")
    if provenance.get("sx_rows") != 24 or provenance.get("sx_significant_interactions_p05") != 17:
        fail(f"SX_SY_provenance sx={provenance.get('sx_rows')}/{provenance.get('sx_significant_interactions_p05')}")


def main() -> None:
    check_baseline(load("baseline_table.json"))
    check_fdr(load("exposure_response.json"))
    check_cohorts(load("cohort_summary.json"))
    check_interaction(
        load("interaction_tests.json"),
        json.loads((SRC / "SX_SY_provenance.json").read_text(encoding="utf-8")),
    )
    print("reference values: all equal")


if __name__ == "__main__":
    main()
