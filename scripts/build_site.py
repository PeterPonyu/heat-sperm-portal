#!/usr/bin/env python3
"""Write the static site to web/out from the aggregate JSON files in web/public/data.

    python3 scripts/build_site.py                    # links relative, for a local look
    SITE_BASE_PATH=/heat-sperm-portal python3 scripts/build_site.py

Only the Python standard library is needed. Styles, script, fonts and pictures are in web/src.
Every number on a page is read from the JSON files; nothing is estimated here.
"""

from __future__ import annotations

import html
import json
import math
import os
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "web" / "public" / "data"
SRC = ROOT / "web" / "src"
OUT = ROOT / "web" / "out"

BASE = os.environ.get("SITE_BASE_PATH", os.environ.get("NEXT_PUBLIC_BASE_PATH", "")).rstrip("/")
PUBLIC = os.environ.get("SITE_URL", "https://peterponyu.github.io/heat-sperm-portal").rstrip("/")
REPO = "https://github.com/PeterPonyu/heat-sperm-portal"

e = html.escape


def tie(text: str) -> str:
    """No line break between a number and its unit."""
    return re.sub(r"(\d) (°C|%|SD\b|mL\b|million|points\b|percentage points\b|days\b)", "\\1\u00a0\\2", text)


def load(name: str) -> dict:
    return json.loads((DATA / f"{name}.json").read_text(encoding="utf-8"))


cohort = load("cohort_summary")
baseline = load("baseline_table")
response = load("exposure_response")
interaction = load("interaction_tests")
sensitivity = load("sensitivity")
provenance = load("provenance_manifest")

# ------------------------------------------------------------------ words

CITIES = ["Wuhan", "Chongqing"]
CITY_CLASS = {"Wuhan": "w", "Chongqing": "c", "Wenzhou": "z", "Xiamen": "x"}

# key: (short name, full name, stage)
MEASURES = {
    "volume": ("Semen volume", "Semen volume", "pre"),
    "sc_pre": ("Sperm concentration", "Sperm concentration before freezing", "pre"),
    "tsc": ("Total sperm count", "Total sperm count", "pre"),
    "pr_pre": ("Progressive motility", "Progressive motility before freezing", "pre"),
    "im_pre": ("Immotile sperm", "Immotile sperm before freezing", "pre"),
    "sc_post": ("Sperm concentration", "Sperm concentration after thawing", "post"),
    "pr_post": ("Progressive motility", "Progressive motility after thawing", "post"),
    "np_post": ("Non-progressive motility", "Non-progressive motility after thawing", "post"),
    "survival_post": ("Survival rate", "Survival rate after thawing", "post"),
}
CHART_MEASURES = ["volume", "sc_pre", "tsc", "pr_pre", "sc_post", "pr_post", "np_post", "survival_post"]

UNIT = {
    "mL": "mL",
    "percentage points": "percentage points",
    "x10^6/mL": "million/mL",
    "x10^6 per ejaculate": "million",
}
UNIT_SHORT = {**UNIT, "percentage points": "points"}
UNIT_LEVEL = {**UNIT, "percentage points": "% of sperm"}

# key: (name, definition, what an estimate compares)
HEAT = {
    "anyhw3": (
        "Heatwave, 35 °C or more",
        "At least 3 days in a row with a daily maximum of 35 °C or more",
        "Samples with such a heatwave in the period, compared with samples without",
    ),
    "hwp95": (
        "Heatwave by local standard",
        "At least 3 days in a row at or above the 95th percentile of the warm season",
        "Samples with such a heatwave in the period, compared with samples without",
    ),
    "tmax": (
        "Each 1 °C warmer",
        "Mean of the daily maximum temperature in the period",
        "Change for every 1 °C more in the period",
    ),
}
HEAT_DAYS = {
    "ht30": "Days at 30 °C or more",
    "ht32": "Days at 32 °C or more",
    "ht35": "Days at 35 °C or more",
    "htp90": "Days at or above the 90th percentile of the warm season",
    "htp95": "Days at or above the 95th percentile of the warm season",
    "hw2": "Heatwave days, 2 or more in a row at 35 °C or more",
    "hw3": "Heatwave days, 3 or more in a row at 35 °C or more",
    "hw4": "Heatwave days, 4 or more in a row at 35 °C or more",
}
WINDOWS = ["w70_90", "w15_69", "w0_9", "w0_90"]
WINDOW = {
    "w70_90": ("70–90 days before", "Spermatogonial proliferation", 70, 90),
    "w15_69": ("15–69 days before", "Meiosis and spermiogenesis", 15, 69),
    "w0_9": ("0–9 days before", "Epididymal transit", 0, 9),
    "w0_90": ("0–90 days before", "Full spermatogenic window", 0, 90),
}
# Scale of the charts: lowest and highest value, ruled line every, label every, digits.
SCALE = {
    "anyhw3": (-0.6, 0.2, 0.1, 0.2, 1),
    "hwp95": (-0.4, 0.4, 0.1, 0.2, 1),
    "tmax": (-0.03, 0.015, 0.005, 0.01, 2),
}
HEAT = {k: tuple(tie(t) for t in v) for k, v in HEAT.items()}
HEAT_DAYS = {k: tie(v) for k, v in HEAT_DAYS.items()}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DEFAULT = ("pr_post", "anyhw3")

# ------------------------------------------------------------------ numbers


def sign(text: str) -> str:
    """Hyphen to minus sign."""
    return text.replace("-", "−") if text.startswith("-") else text


def fixed(value, digits=4) -> str:
    return "–" if value is None else sign(f"{value:.{digits}f}")


def plain(value, digits=3) -> str:
    if value is None:
        return "–"
    text = f"{value:,.{digits}f}"
    return sign(text.rstrip("0").rstrip(".") if "." in text else text)


def count(value) -> str:
    return "–" if value is None else f"{round(value):,}"


def pval(value) -> str:
    if value is None:
        return "–"
    if value != 0 and abs(value) < 0.0001:
        mantissa, exponent = f"{value:.2e}".split("e")
        return f"{mantissa}e−{int(exponent[1:])}"
    return f"{value:.4f}"


# Rows of the 156 estimates by (heat, measure, city, window).
EST = {(r["exposure_metric"], r["outcome"], r["cohort"], r["window"]): r for r in response["rows"]}
SD = {(r["cohort"], r["outcome"]): r for r in baseline["rows"]}
PAIRS = [(c, m) for m in CHART_MEASURES for c in CITIES if ("tmax", m, c, "w0_90") in EST]


def native(row, short=True) -> str:
    effect = row.get("native")
    if not effect:
        return ""
    return f"{sign(str(effect['effect']))} {(UNIT_SHORT if short else UNIT)[effect['unit']]}"


def label(row) -> str:
    text = native(row) or f"{fixed(row['beta_sd'])} SD"
    return text if row["beta_sd"] < 0 or text.startswith("−") else "+" + text


# ------------------------------------------------------------------ page frame

PAGES = [
    ("exposure/", "Estimates"),
    ("interaction/", "City by city"),
    ("sensitivity/", "Other definitions"),
    ("cohort/", "Cities and weather"),
    ("baseline/", "Semen measures"),
    ("provenance/", "Figures"),
]
NAME = "Heat and donor sperm"


def frame(path: str, title: str, description: str, body: str, absolute: bool = False) -> str:
    """One page. `path` is '' or 'cohort/'. The 404 page needs absolute links, because it is served at any depth."""
    up = f"{BASE}/" if absolute else ("../" if path else "")
    here = "" if absolute else path
    nav = "".join(
        f'<li><a href="{up}{p}"{" aria-current=page" if p == here else ""}>{e(t)}</a></li>' for p, t in PAGES
    )
    full = title if not path and not absolute else f"{title} | {NAME}"
    assert len(description) < 160, (path, len(description))
    text, script, rest = body.partition("<script")
    body = re.sub(r"<(p|figcaption|dd)\b.*?</\1>", lambda m: re.sub(r"(\d+–\d+)\u00a0days", "<span class=nw>\\1 days</span>", m[0]), tie(text), flags=re.S) + script + rest
    canonical = "" if absolute else f'<link rel="canonical" href="{PUBLIC}/{path}">\n'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<script src="{up}assets/theme.js"></script>
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(full)}</title>
<meta name="description" content="{e(description)}">
<meta name="robots" content="noindex, nofollow">
{canonical}<meta property="og:title" content="{e(full)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{PUBLIC}/{path}">
<meta property="og:image" content="{PUBLIC}/assets/og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0f1513" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
<link rel="preload" href="{up}assets/fonts/day-sans-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{up}assets/fonts/day-serif-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/site.css">
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>
<header class="top"><div class="wide">
<a class="name" href="{up or './'}">{NAME}</a>
<nav aria-label="Pages of this site"><ul>{nav}<li class="me"><a href="https://peterponyu.github.io/">Zeyu Fu</a></li></ul></nav>
<p class="right"><a href="https://peterponyu.github.io/">Zeyu Fu</a><button type="button" data-theme-toggle><span class="when-light">Dark</span><span class="when-dark">Light</span><span class="vh"> colours</span></button></p>
</div></header>
<main id="main" class="wide">
{body}
</main>
<footer class="foot"><div class="wide">
<p>Unpublished research of <a href="https://peterponyu.github.io/">Zeyu Fu</a>. These pages hold group statistics only. Records of single donors stay on the computer where they were analysed (<a href="{REPO}/blob/master/DATA_POLICY.md">data policy</a>).</p>
<ul><li><a href="{REPO}">Code and tables on GitHub</a></li><li><a href="{up}data/manifest.json">List of data files (JSON)</a></li><li><a href="{REPO}/tree/site-2026-12">Earlier version of this site</a></li></ul>
</div></footer>
<script src="{up}assets/site.js" defer></script>
</body>
</html>
"""


def table(head, rows, cls="", caption="", foot="") -> str:
    """head: list of (text, class). rows: list of lists of cells; a cell is text or (text, class). First cell is the row header."""
    out = [f'<table class="t {cls}">']
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append("<thead><tr>" + "".join(f'<th scope="col"{f" class={k}" if k else ""}>{t}</th>' for t, k in head) + "</tr></thead><tbody>")
    for row in rows:
        cells = []
        for i, cell in enumerate(row):
            text, k = cell if isinstance(cell, tuple) else (cell, head[i][1])
            tag = "th scope=row" if i == 0 else "td"
            cells.append(f'<{tag}{f" class={chr(34)}{k}{chr(34)}" if k else ""}>{text}</{tag.split()[0]}>')
        out.append("<tr>" + "".join(cells) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out) + foot


def scroller(inner: str, name: str) -> str:
    return f'<div class="scroll" role="region" aria-label="{e(name)}" tabindex="0">{inner}</div>'


def city(name: str) -> str:
    return f'<span class="city {CITY_CLASS[name]}">{name}</span>'


# ------------------------------------------------------------------ the 90-day chart


def est(row, text=True) -> str:
    """One estimate: a box as wide as its days and as high as its 95 % interval, with a line at the estimate."""
    _, _, d0, d1 = WINDOW[row["window"]]
    lo, hi = SCALE[row["exposure_metric"]][:2]
    b, c0, c1 = row["beta_sd"], row["ci_low_sd"], row["ci_high_sd"]
    k = "est " + row["window"] + (" sig" if row["fdr_significant"] else "")
    style = f"--d0:{d0};--d1:{d1};--b:{b};--lo:{c0};--hi:{c1}"
    if not text:
        return f'<i class="{k}" style="{style}"><i class="b"></i></i>'
    # The label stands on the side away from zero, unless there is no room for it. In narrow columns it takes two lines.
    side = "dn" if b < 0 else "up"
    room = {"dn": (c0 - lo) / (hi - lo), "up": (hi - c1) / (hi - lo)}
    if room[side] < (0.22 if row["window"] in ("w0_9", "w0_90") else 0.1):
        side = max(room, key=room.get)
    number, unit = label(row).replace("/", "/<wbr>").split(" ", 1)
    return f'<div class="{k} {side}" style="{style}"><i class="b"></i><span class="lab">{number}<small> {unit}</small></span></div>'


def ticks(heat: str) -> str:
    """Labels of the value axis."""
    lo, hi, _, step, digits = SCALE[heat]
    out = []
    for k in range(int(hi / step + 1e-6), int(lo / step - 1e-6) - 1, -1):
        v = k * step
        text = "0" if k == 0 else ("+" if v > 0 else "−") + f"{abs(v):.{digits}f}"
        out.append(f'<span style="--y:{(hi - v) / (hi - lo):.4f}">{text}</span>')
    return "".join(out)


def lines(heat: str) -> str:
    """Ruled lines across the values; a darker one at each label. The lines across the days are in GRID."""
    lo, hi, step, label_step = SCALE[heat][:4]
    n, every = round((hi - lo) / step), round(label_step / step)
    first = round(hi / step)
    return "".join(f'<i style="--y:{i / n:.4f}"{" class=m" if (first - i) % every == 0 else ""}></i>' for i in range(1, n))


def day_lines() -> str:
    """Graph paper: one square is one day wide, a darker line every 10 days."""
    fine = "".join(f"M{d} 0V1" for d in range(91) if d % 10)
    bold = "".join(f"M{d} 0V1" for d in range(10, 90, 10))
    return (
        '<svg class="grid" viewBox="0 0 90 1" preserveAspectRatio="none" aria-hidden="true">'
        f'<path class="f" d="{fine}"/><path class="h" d="{bold}"/></svg>'
    )


GRID = day_lines()


def who(city_name: str, measure: str) -> str:
    r = EST.get(("anyhw3", measure, city_name, "w0_90"))
    return f"{count(r['n'])} samples, {count(r['n_donors'])} donors" if r else "no estimate for this measure"


def chart(measure: str, heat: str) -> str:
    missing = "" if ("tmax", measure, "Wuhan", "w0_90") in EST else " no-w"
    out = [f'<div class="days{missing}" id="days">']
    heads = "".join(
        f'<p class="{w}" style="--d0:{WINDOW[w][2]};--d1:{WINDOW[w][3]}"><b>{WINDOW[w][0].split(" ")[0]}<em> days</em></b> <span>{WINDOW[w][1]}</span></p>'
        for w in WINDOWS[:3]
    )
    out.append(f'<div class="heads" aria-hidden="true">{heads}</div><div class="headw" aria-hidden="true"><p><b>All 90<em> days</em></b> <span>together</span></p></div>')
    for c in CITIES:
        k = CITY_CLASS[c]
        rows = {w: EST.get((heat, measure, c, w)) for w in WINDOWS}
        years = next(x for x in cohort["cohorts"] if x["city"] == c)
        name = f'<p class="cname {k}"><b>{c}</b> <span>{years["period_start_year"]}–{years["period_end_year"]}</span><span class="who">{who(c, measure)}</span></p>'
        out.append(f'<div class="yax {k}" aria-hidden="true">{ticks(heat)}</div>')
        out.append(name)
        out.append(f'<div class="plot {k}" aria-hidden="true">{GRID}<div class="hl">{lines(heat)}</div><i class="zero"></i>{"".join(est(rows[w]) for w in WINDOWS[:3] if rows[w])}</div>')
        out.append(f'<div class="plot whole {k}" aria-hidden="true"><div class="hl">{lines(heat)}</div><i class="zero"></i>{est(rows["w0_90"]) if rows["w0_90"] else ""}</div>')
    marks = "".join(f'<span style="--d:{d}">{d}</span>' for d in range(70, 0, -10))
    out.append(f'<div class="ruler" aria-hidden="true"><span class="k from" style="--d:90">90<em> days before</em></span>{marks}<span class="k to" style="--d:0">sample</span></div>')
    out.append("</div>")
    return "".join(out)


def mini(measure: str, heat: str, c: str) -> str:
    rows = [EST.get((heat, measure, c, w)) for w in WINDOWS]
    if not rows[0]:
        return f'<span class="mini {CITY_CLASS[c]} none"></span>'
    return (
        f'<span class="mini {CITY_CLASS[c]}"><span class="plot"><i class="zero"></i>{"".join(est(r, False) for r in rows[:3])}</span>'
        f'<span class="plot whole"><i class="zero"></i>{est(rows[3], False)}</span></span>'
    )


def picker(measure: str, heat: str) -> str:
    out = ['<div class="pick" id="pick" role="group" aria-label="Semen measure">']
    out.append(f'<p class="cols" aria-hidden="true"><span>{city("Wuhan")}</span><span>{city("Chongqing")}</span></p>')
    for stage, title in (("pre", "Before freezing"), ("post", "After thawing")):
        out.append(f'<p class="stage">{title}</p>')
        for m in CHART_MEASURES:
            if MEASURES[m][2] == stage:
                out.append(
                    f'<button type="button" data-m="{m}" aria-label="{MEASURES[m][1]}" aria-pressed="{str(m == measure).lower()}"><span class="n">{MEASURES[m][0]}</span>'
                    f"{mini(m, heat, 'Wuhan')}{mini(m, heat, 'Chongqing')}</button>"
                )
    out.append("</div>")
    return "".join(out)


NUM_HEAD = [
    ("Days before the sample", ""), ("Estimate, SD", "num"), ("95 % interval, SD", "num"), ("In units of the measure", "num"),
    ("P", "num"), ("q", "num"), ("Samples", "num"), ("Donors", "num"),
]


def number_cells(r) -> list[str]:
    return [
        fixed(r["beta_sd"]), f'{fixed(r["ci_low_sd"])} to {fixed(r["ci_high_sd"])}', native(r) or "–",
        pval(r["p_value"]), pval(r["q_value"]), count(r["n"]), count(r["n_donors"]),
    ]


def number_table(measure: str, heat: str) -> str:
    out = ['<table class="t numbers" id="numbers"><caption class="vh">The numbers of the chart</caption><thead><tr>']
    out += [f'<th scope="col"{" class=num" if k else ""}>{t}</th>' for t, k in NUM_HEAD]
    out.append("</tr></thead>")
    for c in CITIES:
        rows = [EST.get((heat, measure, c, w)) for w in WINDOWS]
        out.append(f'<tbody data-c="{c}"><tr class="g"><th colspan="8" scope="rowgroup">{city(c)}</th></tr>')
        for w, r in zip(WINDOWS, rows):
            if r:
                cells = number_cells(r)
                out.append(
                    f'<tr{" class=sig" if r["fdr_significant"] else ""}><th scope="row">{WINDOW[w][0].replace(" before", "")}</th>'
                    + "".join(f'<td class="num n{i + 1}">{v}</td>' for i, v in enumerate(cells)) + "</tr>"
                )
        if not rows[0]:
            out.append('<tr class="no"><td colspan="8">No estimate for this measure.</td></tr>')
        out.append("</tbody>")
    out.append("</table>")
    return "".join(out)


def sd_note(measure: str) -> str:
    vals = [(c, SD.get((c, measure))) for c in CITIES if ("tmax", measure, c, "w0_90") in EST]
    vals = [(c, r) for c, r in vals if r]
    if not vals:
        return "No standard deviation in units of the measure is available here."
    unit = UNIT[vals[0][1]["native_unit"]]
    return tie("1 SD of this measure is " + " and ".join(f"{plain(r['sd'])} {unit} in {c}" for c, r in vals) + ".")


def chart_data() -> str:
    """Everything the page's script needs to redraw the chart, already formatted."""
    d = {
        "heat": {k: {"name": v[0], "what": v[2], "scale": SCALE[k][:2], "ticks": ticks(k), "lines": lines(k)} for k, v in HEAT.items()},
        "measure": {m: {"name": MEASURES[m][1], "sd": sd_note(m)} for m in CHART_MEASURES},
        "days": {w: [WINDOW[w][0].replace(" before", ""), WINDOW[w][2], WINDOW[w][3]] for w in WINDOWS},
        "est": {},
    }
    for (heat, m, c, w), r in EST.items():
        d["est"][f"{heat} {m} {c} {w}"] = [r["beta_sd"], r["ci_low_sd"], r["ci_high_sd"], int(r["fdr_significant"]), label(r)] + number_cells(r)
    return json.dumps(d, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


# ------------------------------------------------------------------ temperature

T_MAX = 45


def months(city_name: str, samples=True) -> str:
    rows = [r for r in cohort["weather_monthly"] if r["city"] == city_name]
    bars = "".join(
        f'<div class="mo" style="--a:{r["p10_tmax"]};--z:{r["p90_tmax"]};--m:{r["mean_tmax"]}"><i></i><b>{MONTHS[r["month"] - 1][0]}</b>'
        f'<span class="vh">{MONTHS[r["month"] - 1]}: mean {plain(r["mean_tmax"], 2)} °C, 10th to 90th percentile {plain(r["p10_tmax"], 2)} to {plain(r["p90_tmax"], 2)} °C</span></div>'
        for r in rows
    )
    lines = "".join(f'<i class="tl{" hot" if t == 35 else ""}" style="--t:{t}"><span>{t}{" °C" if t == 35 else ""}</span></i>' for t in (0, 10, 20, 30, 35, 40))
    return f'<div class="year {CITY_CLASS[city_name]}"><div class="tplot">{lines}<div class="mos">{bars}</div></div></div>'


def hot_table(city_name: str) -> str:
    rows = [r for r in cohort["weather_annual_hot_days"] if r["city"] == city_name]
    return table(
        [("Year", ""), ("Hottest day", "num"), ("Days at 35 °C or more", "num")],
        [[str(r["year"]), f'<span class="heat" style="--t:{r["max_tmax"]}">{fixed(r["max_tmax"], 1)} °C</span>', count(r["days_tmax_ge_35"])] for r in rows],
        "hot", f'<span class="vh">{city_name}, </span>hot days by year',
    )


# ------------------------------------------------------------------ pages


def page_home() -> str:
    m, h = DEFAULT
    co = {c["city"]: c for c in cohort["cohorts"]}
    n = {c: EST[("anyhw3", "volume", c, "w0_90")] for c in CITIES}
    sig = sum(r["fdr_significant"] for r in response["rows"])
    who_table = table(
        [("", ""), (city("Wuhan"), "num"), (city("Chongqing"), "num")],
        [
            ["Years"] + [f'{co[c]["period_start_year"]}–{co[c]["period_end_year"]}' for c in CITIES],
            ["Samples, up to"] + [count(n[c]["n"]) for c in CITIES],
            ["Donors, up to"] + [count(n[c]["n_donors"]) for c in CITIES],
        ],
        "whotable", '<span class="vh">Samples behind the estimates</span>',
    )
    radios = "".join(
        f'<label><input type="radio" name="heat" value="{k}"{" checked" if k == h else ""}><span><b>{v[0]}</b> <small>{v[1]}</small></span></label>' for k, v in HEAT.items()
    )
    options = "".join(
        f'<optgroup label="{t}">' + "".join(f'<option value="{k}"{" selected" if k == m else ""}>{MEASURES[k][1]}</option>' for k in CHART_MEASURES if MEASURES[k][2] == s) + "</optgroup>"
        for s, t in (("pre", "Before freezing"), ("post", "After thawing"))
    )
    years = {(r["outcome"], r["window"], r["variant"]): r["beta_sd"] for r in sensitivity["rows"] if r["family"] == "pandemic_exclusion"}
    before, after = (years[("survival_post", "w0_90", v)] for v in ("all years 2020-2024", "excluding 2020-2021"))
    wdist = {(r["city"], r["metric"]): r for r in cohort["exposure_distributions"]}
    tm = {c: wdist[(c, "tmax_w0_90")] for c in CITIES}
    climate = "".join(
        f'<section class="clim"><h3>{city(c)} <span>{co[c]["weather_record_start"][:4]}–{co[c]["weather_record_end"][:4]}, {count(co[c]["weather_days_observed"])} days of weather</span></h3>'
        f'<div class="two">{months(c)}{hot_table(c)}</div>'
        f'<p>The 90 days before a sample had a mean daily maximum of {plain(tm[c]["median"], 2)} °C (median of the samples; the middle half lies between {plain(tm[c]["p25"], 2)} and {plain(tm[c]["p75"], 2)} °C).</p></section>'
        for c in CITIES
    )
    body = f"""
<div class="intro">
<div><h1>Heat in the 90 days before a sperm donation</h1>
<p class="lead">Donor semen from Wuhan and Chongqing, measured before freezing and after thawing, set against the daily maximum temperature of the 90 days before each sample. In these days its sperm were formed.</p></div>
{who_table}
</div>
<section class="lab-bench" aria-labelledby="chart-title">
<fieldset class="heat-choice" id="heat"><legend>Heat in the period</legend>{radios}</fieldset>
<label class="msel">Semen measure <select id="msel">{options}</select></label>
<div class="bench">
{picker(m, h)}
<figure class="main-chart">
<h2 id="chart-title">{MEASURES[m][1]}</h2>
<p class="sub" id="chart-sub">{HEAT[h][2]}, in standard deviations (SD).</p>
{chart(m, h)}
<figcaption>Each box spans the days in which heat was counted and the 95 % interval; the line in it is the estimate. Below zero means less with more heat. <span class="key sig">Filled</span> boxes have a q value below 0.05, <span class="key">open</span> ones do not; q is corrected for all 156 estimates. Points are percentage points. <span id="sd-note">{sd_note(m)}</span> <span class="phone">{"; ".join(f"{WINDOW[w][0].replace(' before', '')}: {WINDOW[w][1][0].lower() + WINDOW[w][1][1:]}" for w in WINDOWS[:3])}.</span></figcaption>
<p class="vh" aria-live="polite" id="say"></p>
</figure>
</div>
<details class="nums" open><summary>The numbers of this chart</summary>{scroller(number_table(m, h), "The numbers of this chart")}</details>
</section>

<section class="read"><h2>What lies behind an estimate</h2><div class="cols2">
<div><h3>One estimate, one regression</h3><p>There are 13 pairs of city and semen measure, 4 periods and 3 ways to count heat: 156 estimates, of which {sig} have a q value below 0.05. <a href="exposure/">All 156 are on one page.</a></p></div>
<div><h3>What is accounted for</h3><p>Donor age, days of abstinence, season and calendar year. Several samples of one donor are treated as belonging together. The q values are corrected with the Benjamini–Hochberg method.</p></div>
<div><h3>Limits</h3><p>These are associations and do not show that heat is the cause. Temperature is that of the city, not of the single donor, and the two cities were studied in different years.</p></div>
<div><h3>Some estimates depend on the years counted</h3><p>Without 2020 and 2021 the estimate for survival after a heatwave in Chongqing (0–90 days) changes from {fixed(before)} to {fixed(after)} SD. <a href="sensitivity/">More such checks</a></p></div>
</div></section>

<section class="weather"><h2>How hot it was</h2>
<p class="wide-text">Daily maximum temperature by month: the column reaches from the 10th to the 90th percentile, the line in it is the mean. The colour is the temperature.</p>
<div class="climates">{climate}</div>
<p><a href="cohort/">Four cities, donors and samples by year</a></p></section>

<section class="more"><h2>The other pages</h2>
<dl>
<div><dt><a href="exposure/">Estimates</a></dt><dd>156 estimates side by side, and a table that can be filtered.</dd></div>
<div><dt><a href="interaction/">City by city</a></dt><dd>Whether hot days go with the same change in Wuhan and in Chongqing: 25 tests.</dd></div>
<div><dt><a href="sensitivity/">Other definitions</a></dt><dd>452 further estimates: other temperature limits, air pollution, humidity, the years without 2020–2021, an earlier sample.</dd></div>
<div><dt><a href="cohort/">Cities and weather</a></dt><dd>Samples, donors, age, abstinence and temperature in Wuhan, Chongqing, Wenzhou and Xiamen.</dd></div>
<div><dt><a href="baseline/">Semen measures</a></dt><dd>Median, middle half, mean and standard deviation of every measure in both cities.</dd></div>
<div><dt><a href="provenance/">Figures</a></dt><dd>The 15 figures of the article with their scripts and input tables.</dd></div>
</dl></section>
<script type="application/json" id="chart-data">{chart_data()}</script>
"""
    return frame("", "Heat in the 90 days before a sperm donation", "Heat in the 90 days before a donation and the quality of donor sperm in Wuhan and Chongqing: 156 estimates with 95 % intervals, by period.", body)


def ci(b, lo, hi, scale, filled, k="") -> str:
    """A lying interval with a line at the estimate; the zero line runs through every row of a table."""
    a, z = scale
    if b is None:
        return f'<span class="ci" style="--min:{a};--max:{z}"></span>'
    box = f'<i class="box{" sig" if filled else ""}" style="--lo:{lo};--hi:{hi};--b:{b}"></i>' if lo is not None else f'<i class="tick" style="--b:{b}"></i>'
    return f'<span class="ci {k}" style="--min:{a};--max:{z}" aria-hidden="true">{box}</span>'


def axis(scale, digits) -> str:
    a, z = scale
    show = lambda v: "0" if v == 0 else ("+" if v > 0 else "−") + (f"{abs(v):g}" if digits is None else f"{abs(v):.{digits}f}")
    right = f"<i class=r>{show(z)}</i>" if z / (z - a) > 0.36 else ""
    return f'<span class="ax" style="--min:{a};--max:{z}" aria-hidden="true"><i>{show(a)}</i><i class="o">0</i>{right}</span>'


def chart_link(measure: str, heat: str) -> str:
    return f"../?measure={measure}&amp;heat={heat}"


def page_exposure() -> str:
    blocks = []
    for heat, (name, definition, what) in HEAT.items():
        scale, digits = SCALE[heat][:2], 3 if heat == "tmax" else 1
        head = "".join(
            f'<th scope="col">{WINDOW[w][0].replace(" before", "") if w != "w0_90" else "All 90 days"}<small>{WINDOW[w][1]}</small>{axis(scale, digits)}</th>' for w in WINDOWS
        )
        rows = []
        for m in CHART_MEASURES:
            for i, c in enumerate(c for c in CITIES if (c, m) in PAIRS):
                cells = []
                for w in WINDOWS:
                    r = EST[(heat, m, c, w)]
                    cells.append(
                        f'<td{" class=sig" if r["fdr_significant"] else ""}><span class="v">{fixed(r["beta_sd"])}</span>'
                        + ci(r["beta_sd"], r["ci_low_sd"], r["ci_high_sd"], scale, r["fdr_significant"], CITY_CLASS[c]) + "</td>"
                    )
                title = f'<a href="{chart_link(m, heat)}">{MEASURES[m][1]}</a>' if i == 0 else f'<span class="vh">{MEASURES[m][1]}</span>'
                rows.append(f'<tr{" class=again" if i else ""}><th scope="row">{title}</th><td class="ct">{city(c)}</td>{"".join(cells)}</tr>')
        blocks.append(
            f'<section><h2>{name}</h2><p class="wide-text">{definition}. {what}.</p>'
            f'<table class="m"><caption class="vh">{name}: estimates in standard deviations</caption><thead><tr><th scope="col">Semen measure</th><th scope="col" class="ct">City</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></section>'
        )
    full = []
    for (heat, m, c, w) in sorted(EST, key=lambda k: (list(HEAT).index(k[0]), CHART_MEASURES.index(k[1]), CITIES.index(k[2]), WINDOWS.index(k[3]))):
        r = EST[(heat, m, c, w)]
        cells = [
            HEAT[heat][0], WINDOW[w][0].replace(" before", ""), fixed(r["beta_sd"]), fixed(r["se_sd"]), f'{fixed(r["ci_low_sd"])} to {fixed(r["ci_high_sd"])}',
            native(r) or "–", pval(r["p_value"]), pval(r["q_value"]), count(r["n"]), count(r["n_donors"]),
        ]
        full.append(
            f'<tr data-city="{c}" data-measure="{m}" data-period="{w}" data-heat="{heat}" data-q="{int(r["fdr_significant"])}"{" class=sig" if r["fdr_significant"] else ""}>'
            f'<th scope="row">{MEASURES[m][1]} {city(c)}</th>' + "".join(f'<td class="{"num " if i > 1 else ""}f{i}">{v}</td>' for i, v in enumerate(cells)) + "</tr>"
        )
    select = lambda name, label, options: f'<label>{label} <select name="{name}"><option value="">All</option>' + "".join(f'<option value="{k}">{v}</option>' for k, v in options) + "</select></label>"
    filters = (
        '<form class="filters" data-for="all" data-short="volume">'
        + select("city", "City", [(c, c) for c in CITIES]) + select("measure", "Semen measure", [(m, MEASURES[m][1]) for m in CHART_MEASURES])
        + select("period", "Days before the sample", [(w, WINDOW[w][0].replace(" before", "")) for w in WINDOWS]) + select("heat", "Heat", [(k, v[0]) for k, v in HEAT.items()])
        + '<label class="tick"><input type="checkbox" name="q"> q below 0.05 only</label><output aria-live="polite"></output></form>'
    )
    heads = ["Measure and city", "Heat", "Days", "Estimate, SD", "SE", "95 % interval, SD", "In units of the measure", "P", "q", "Samples", "Donors"]
    sig = sum(r["fdr_significant"] for r in response["rows"])
    body = f"""
<div class="title"><h1>156 estimates side by side</h1>
<p class="lead">Thirteen pairs of city and semen measure, four periods before the sample, three ways to count heat. Each number is the change in standard deviations (SD) of the measure; the box is its 95 % interval, the upright line is zero. Bold numbers and filled boxes have a q value below 0.05: {sig} of 156.</p></div>
{"".join(blocks)}
<section><h2>The same estimates with P, q and numbers of samples</h2>
<p class="wide-text">Linear regression of each measure, put on one scale within its city; the standard errors allow for several samples of one donor. The regressions take account of donor age, days of abstinence, season and calendar year. The q values are corrected with the Benjamini–Hochberg method over all 156 tests, not within one city or measure. Points are percentage points.</p>
{filters}
<div class="scroll" role="region" aria-label="All 156 estimates" tabindex="0"><table class="t full" id="all"><thead><tr>{"".join(f'<th scope="col"{" class=num" if i > 2 else ""}>{t}</th>' for i, t in enumerate(heads))}</tr></thead><tbody>{"".join(full)}</tbody></table></div>
<p class="file"><a href="../data/exposure_response.json">These estimates as JSON</a></p></section>
"""
    return frame("exposure/", "156 estimates of heat and semen quality", "Heat before the sample and eight semen measures in Wuhan and Chongqing: 156 estimates with 95 % intervals, P and q values, samples and donors.", body)


LIMITS = [("ht35_w0_90", "35 °C or more"), ("ht32_w0_90", "32 °C or more"), ("ht30_w0_90", "30 °C or more")]


def page_interaction() -> str:
    rows = interaction["rows"]
    first = next(r for r in rows if r["n_obs"] is None)
    pairs = [r for r in rows if r["n_obs"] is not None]
    n, donors = {r["n_obs"] for r in pairs}, {r["n_donors"] for r in pairs}
    assert len(n) == len(donors) == 1
    scale = (-0.15, 0.15)
    order = ["volume", "sc_pre", "tsc", "pr_pre", "im_pre", "sc_post", "pr_post", "np_post"]
    blocks = []
    for key, limit in LIMITS:
        body = []
        for m in order:
            r = next(x for x in pairs if x["exposure_metric"] == key and x["outcome"] == m)
            w, c = r["beta_wuhan_sd"], r["beta_chongqing_sd"]
            sig = r["heterogeneous_at_0_05"]
            pair = f'<span class="ci two" style="--min:{scale[0]};--max:{scale[1]}" aria-hidden="true"><i class="link" style="--lo:{min(w, c)};--hi:{max(w, c)}"></i><i class="dot w" style="--b:{w}"></i><i class="dot c" style="--b:{c}"></i></span>'
            body.append(
                f'<tr{" class=sig" if sig else ""}><th scope="row">{MEASURES[m][1]}</th><td class="num a1">{fixed(w)}</td><td class="num a2">{fixed(c)}</td><td class="g a3">{pair}</td>'
                f'<td class="num a4">{fixed(r["beta_interaction_sd"])}</td><td class="num a5">{fixed(r["ci_low_interaction"])} to {fixed(r["ci_high_interaction"])}</td><td class="num a6">{pval(r["p_interaction"])}</td></tr>'
            )
        blocks.append(
            f'<section><h2>Days at {limit}</h2><table class="t pairs"><caption class="vh">Change for every 10 more days at {limit}, in standard deviations</caption>'
            f'<thead><tr><th scope="col">Semen measure</th><th scope="col" class="num">{city("Wuhan")}</th><th scope="col" class="num">{city("Chongqing")}</th><th scope="col" class="g">{axis(scale, 2)}</th>'
            f'<th scope="col" class="num">Difference</th><th scope="col" class="num">95 % interval</th><th scope="col" class="num">P</th></tr></thead><tbody>{"".join(body)}</tbody></table></section>'
        )
    body = f"""
<div class="title"><h1>Do hot days go with the same change in both cities?</h1>
<p class="lead">The change in each semen measure for every 10 more hot days in the 90 days before the sample, in standard deviations (SD), estimated in {count(n.pop())} samples of {count(donors.pop())} donors. The difference is Wuhan minus Chongqing. Bold rows: the two cities differ with P below 0.05.</p></div>
{"".join(blocks)}
<section><h2>A first test of sperm concentration</h2>
<p class="wide-text">One more test asked whether the number of hot days goes with sperm concentration differently in the two cities. The difference was {fixed(first["beta_interaction_sd"])} SD (P {pval(first["p_interaction"])}). Its table gives no interval, no temperature limit and no number of samples. Sample and scale differ from those of the 24 tests above, so the numbers cannot be compared directly.</p>
<p class="wide-text">All tests are linear regressions on the samples of both cities together, with standard errors that allow for several samples of one donor.</p>
<p class="file"><a href="../data/interaction_tests.json">These tests as JSON</a></p></section>
"""
    return frame("interaction/", "Wuhan and Chongqing compared", "Whether 10 more hot days before the sample go with the same change in eight semen measures in Wuhan and in Chongqing: 25 tests.", body)


# (family, title, text, column key, column names, what the variant column says)
VERDICT = {
    "Association retained after pollutant adjustment": "association kept",
    "Association attenuated after pollutant adjustment": "association weaker",
    "No association in the unadjusted model": "no association before the adjustment",
    "Inconclusive: air-quality subset too small": "too few samples with air data",
    "Mixed": "mixed",
}
FAMILIES = [
    ("pandemic_exclusion", "Without the pandemic years", "Chongqing, heatwave of 35 °C or more. The same regression for all years, without 2020 and 2021, and for 2022 alone, the hottest year. Some regressions for 2022 alone could not be computed and are missing."),
    ("pollutant_adjustment", "Air pollution taken into account", "Air quality added to the regression, for the samples with air-quality data."),
    ("humidity_adjustment", "Humidity taken into account", "Relative humidity added to the regression. 70–90 days before the sample; change for every 1 °C more. The table gives no standard error."),
    ("covariate_adjustment", "Body-mass index and education taken into account", "Body-mass index and education added to the regression, Chongqing. The table gives no standard error."),
    ("threshold_variant", "Other temperature limits", "Hot days counted from other limits. Change for every day more."),
    ("duration_variant", "Heatwaves of other lengths", "Heatwave days counted from 2, 3 or 4 hot days in a row: change for every day more. The last column compares samples with and without a heatwave by the local standard."),
    ("analysis_sample_variant", "An earlier sample", "The regressions on an earlier version of the table of samples, kept to show how much the estimates depend on the choice of samples. Only here are q values given."),
]
CONTRAST = {"exposed vs unexposed": "with or without", "per +1 degrees Celsius": tie("per 1 °C more"), "per +1 day": "per day more"}


def round_scale(rows) -> tuple:
    """Lowest and highest value of the boxes, rounded outwards; zero is always inside."""
    ends = [r["beta_sd"] + s * (r["se_sd"] or 0) for r in rows if r["beta_sd"] is not None for s in (-1, 1)]
    lo, hi = min(ends + [0]), max(ends + [0])
    power = 10 ** math.floor(math.log10((hi - lo) / 10))
    step = next(power * s for s in (1, 2, 5, 10) if power * s >= (hi - lo) / 10)
    lo, hi = math.floor(lo / step) * step, math.ceil(hi / step) * step
    return round(lo, 6), round(max(hi, step), 6)


YEARS = {"all years 2020-2024": "All years, 2020–2024", "excluding 2020-2021": "Without 2020–2021", "2022 only (hottest year)": "2022 only"}


def page_sensitivity() -> str:
    rows = sensitivity["rows"]
    total, sections = 0, []
    for number, (family, title, text) in enumerate(FAMILIES):
        mine = [r for r in rows if r["family"] == family]
        by_year = family == "pandemic_exclusion"
        col = (lambda r: r["variant"]) if by_year else (lambda r: r["exposure_metric"])
        cols = list(dict.fromkeys(col(r) for r in mine))
        if not by_year:
            cols.sort(key=lambda k: (list(HEAT) + list(HEAT_DAYS)).index(k))
            if family == "duration_variant":
                cols.sort(key=lambda k: k == "hwp95")
        name = (lambda k: YEARS[k]) if by_year else (lambda k: HEAT_DAYS[k] if k in HEAT_DAYS else HEAT[k][0])
        contrast = {col(r): CONTRAST[r["exposure_contrast"]] for r in mine}
        # Counts of days share one scale within a table; every other column has its own.
        alike = lambda k: "days" if contrast[k] == "per day more" else "years" if by_year else k
        scale = {k: round_scale([r for r in mine if alike(col(r)) == alike(k)]) for k in cols}
        keys = sorted({(r["cohort"], r["outcome"], r["window"]) for r in mine}, key=lambda k: (WINDOWS.index(k[2]) if by_year else 0, list(CITY_CLASS).index(k[0]), CHART_MEASURES.index(k[1]), WINDOWS.index(k[2])))
        if by_year:
            keys.sort(key=lambda k: k[2] != "w0_90")
        cell = {(r["cohort"], r["outcome"], r["window"], col(r)): r for r in mine}
        assert len(cell) == len(mine), family
        head = "".join(f'<th scope="col">{name(k)}<small>{contrast[k]}</small>{axis(scale[k], None)}</th>' for k in cols)
        body = []
        for c, m, w in keys:
            tds, n = [], 0
            for k in cols:
                r = cell.get((c, m, w, k))
                if not r:
                    tds.append('<td class="none">–</td>')
                    continue
                n += 1
                b, se = r["beta_sd"], r["se_sd"]
                if b is None:
                    tds.append(f'<td data-l="{e(name(k))}"><span class="v">–</span>{ci(None, None, None, scale[k], False)}<small>{VERDICT[r["variant"]]}</small></td>')
                    continue
                more = ([f"SE {fixed(se)}"] if se is not None else []) + [f'P {pval(r["p_value"])}'] + ([f'q {pval(r["q_value"])}'] if r.get("q_value") is not None else []) + [f'{count(r["n"])} samples']
                verdict = f'<span class="as">{VERDICT[r["variant"]]}</span>' if family == "pollutant_adjustment" else ""
                graphic = ci(b, None if se is None else round(b - se, 4), None if se is None else round(b + se, 4), scale[k], True, CITY_CLASS[c])
                tds.append(f'<td data-l="{e(name(k))}"><span class="v">{fixed(b)}</span>{graphic}<small>{", ".join(f"<span>{x}</span>" for x in more)}{", " + verdict if verdict else ""}</small></td>')
            total += n
            body.append(f'<tr data-city="{c}" data-measure="{m}" data-n="{n}"><th scope="row">{MEASURES[m][1]}</th><td class="ct">{city(c)}<small>{WINDOW[w][0].replace(" before", "")}</small></td>{"".join(tds)}</tr>')
        sections.append(
            f'<details{" open" if number == 0 else ""}><summary><h2>{title}</h2> <span>{len(mine)} estimates</span></summary><p class="wide-text">{text}</p>'
            f'<table class="m s{" stack" if len(cols) > 3 else ""}"><caption class="vh">{title}: estimates in standard deviations</caption><thead><tr><th scope="col">Semen measure</th><th scope="col" class="ct">City, days before</th>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></details>'
        )
    assert total == len(rows) == 452
    sources = lambda m, w, v: next(r["beta_sd"] for r in rows if r["family"] == "pandemic_exclusion" and (r["outcome"], r["window"], r["variant"]) == (m, w, v))
    v = ("all years 2020-2024", "excluding 2020-2021")
    body = f"""
<div class="title"><h1>Do the estimates hold when something is changed?</h1>
<p class="lead">452 further estimates: other years, other limits, other samples, and air pollution, humidity, body-mass index or education added. The answer differs. Without 2020 and 2021 the estimate for survival after a heatwave in the 90 days before the sample changes from {fixed(sources("survival_post", "w0_90", v[0]))} to {fixed(sources("survival_post", "w0_90", v[1]))} SD, the one for non-progressive motility only from {fixed(sources("np_post", "w0_90", v[0]))} to {fixed(sources("np_post", "w0_90", v[1]))} SD.</p>
<p>All numbers are changes in standard deviations (SD). The box reaches one standard error (SE) to each side of the estimate; the upright line is zero. The scale stands above each column. These estimates are not part of the 156 on the <a href="../exposure/">page of estimates</a>.</p></div>
<form class="filters" data-for="other"><label>City <select name="city"><option value="">All</option>{"".join(f'<option>{c}</option>' for c in ("Wuhan", "Chongqing", "Wenzhou"))}</select></label>
<label>Semen measure <select name="measure"><option value="">All</option>{"".join(f'<option value="{m}">{MEASURES[m][1]}</option>' for m in CHART_MEASURES)}</select></label><output aria-live="polite"></output></form>
<div class="fam" id="other">{"".join(sections)}</div>
<p class="file">Wenzhou is a supplementary city: it is not in the 156 estimates. <a href="../data/sensitivity.json">These estimates as JSON</a></p>
"""
    return frame("sensitivity/", "Other years, limits and samples", "452 further estimates of heat and semen quality: without the pandemic years, with air pollution or humidity, with other limits, on an earlier sample.", body)


def thermo(lo, hi, mid) -> str:
    """A lying piece of the temperature scale, 0 to 45 °C."""
    return f'<span class="thermo" style="--a:{lo};--z:{hi};--m:{mid}" aria-hidden="true"><i></i></span>'


def page_cohort() -> str:
    cities = cohort["cohorts"]
    pick = lambda c, start: next((s for s in c["samples"] if s["sample_definition"].startswith(start)), None)
    both = lambda s: "–" if not s else f'{count(s["n_samples"])} <small>of {count(s["n_donors"])} donors</small>'
    rows = []
    for c in cities:
        a, b, m = pick(c, "harmonised"), pick(c, "locked"), pick(c, "confirmatory")
        rows.append([
            city(c["city"]), "main analysis" if c["role"] == "primary" else "supplementary",
            f'{c["period_start_year"]}–{c["period_end_year"]}' if c["period_start_year"] else "–", f'{c["weather_record_start"]} to {c["weather_record_end"]}', count(c["weather_days_observed"]),
            count(a["n_samples"]) if a else "–", both(b), both(m),
        ])
    overview = table(
        [("City", ""), ("Part", ""), ("Samples from", ""), ("Weather from", ""), ("Days of weather", "num"), ("All samples", "num"), ("With every measure", "num"), ("In the 156 estimates, up to", "num")],
        rows, "cities", '<span class="vh">Cities, periods, samples and donors</span>',
    )
    climate = []
    for c in cities:
        name = c["city"]
        annual = [r for r in cohort["weather_annual_hot_days"] if r["city"] == name]
        t = table(
            [("Year", ""), ("Days known", "num"), ("30 °C", "num"), ("32 °C", "num"), ("35 °C", "num"), ("Hottest", "num")],
            [[str(r["year"]), count(r["n_days_observed"]), count(r["days_tmax_ge_30"]), count(r["days_tmax_ge_32"]), count(r["days_tmax_ge_35"]), f'<span class="heat" style="--t:{r["max_tmax"]}">{fixed(r["max_tmax"], 1)} °C</span>'] for r in annual],
            "hot more6", f"Days a year at or above, {name}",
        )
        climate.append(f'<section class="clim"><h3>{city(name)}</h3>{months(name)}{t}</section>')
    per_year = [r for r in cohort["samples_by_year"]]
    top = max(r["n_samples"] for r in per_year)
    years = []
    for name in ("Wuhan", "Chongqing", "Wenzhou"):
        mine = [r for r in per_year if r["city"] == name]
        years.append(table(
            [(city(name), ""), ("Samples", "num"), ("", "bar"), ("Donors", "num")],
            [[str(r["year"]), count(r["n_samples"]), f'<i class="len {CITY_CLASS[name]}" style="--v:{r["n_samples"] / top:.4f}"></i>', count(r["n_donors"])] for r in mine],
            "peryear", f'<span class="vh">Samples and donors by year, {name}</span>',
        ))
    cov = {(r["city"], r["variable"]): r for r in cohort["covariates"]}
    dist = {(r["city"], r["metric"]): r for r in cohort["exposure_distributions"]}
    mid = lambda r, d=2: f'{plain(r["median"], d)} <small>({plain(r["p25"], d)} to {plain(r["p75"], d)})</small>'
    donors = table(
        [("City", ""), ("Age of the donors, years", "num"), ("Samples", "num"), ("Days of abstinence", "num"), ("Samples", "num")],
        [[city(n), mid(cov[(n, "age")]), count(cov[(n, "age")]["n"]), mid(cov[(n, "abstinence_days")]), count(cov[(n, "abstinence_days")]["n"])] for n in ("Wuhan", "Chongqing", "Wenzhou")],
        "donors", '<span class="vh">Age and abstinence</span>',
    )
    before = []
    for n in ("Wuhan", "Chongqing", "Wenzhou"):
        for w in ("w0_90", "w70_90"):
            t, h = dist[(n, f"tmax_{w}")], dist[(n, f"ht35_{w}")]
            before.append([f'{city(n)} <small>{WINDOW[w][0]}</small>', thermo(t["p25"], t["p75"], t["median"]), mid(t) + " °C", mid(h), count(t["n"])])
    before = table(
        [("City and period", ""), ('<span class="ax t" style="--min:0;--max:45" aria-hidden="true"><i>0</i><i>45 °C</i></span><span class="vh">Range</span>', "g"), ("Mean daily maximum", "num"), ("Days at 35 °C or more", "num"), ("Samples", "num")],
        before, "before", '<span class="vh">Temperature before the samples</span>',
    )
    monthly = table(
        [("City and month", ""), ("Days", "num"), ("Mean, °C", "num"), ("10th per&shy;centile", "num"), ("90th per&shy;centile", "num")],
        [[f'{city(r["city"])} {MONTHS[r["month"] - 1]}', count(r["n_days"]), plain(r["mean_tmax"], 2), plain(r["p10_tmax"], 2), plain(r["p90_tmax"], 2)] for n in CITY_CLASS for r in cohort["weather_monthly"] if r["city"] == n],
        "monthly", '<span class="vh">Daily maximum temperature by month</span>',
    )
    body = f"""
<div class="title"><h1>Four cities, their samples and their weather</h1>
<p class="lead">Wuhan and Chongqing carry the main analysis. Wenzhou and Xiamen are supplementary; for Xiamen there is weather, but no number of samples. The three counts of samples follow three definitions and are not the same set of records.</p></div>
{scroller(overview, "Cities, periods, samples and donors")}
<section><h2>Temperature through the year</h2>
<p class="wide-text">Daily maximum temperature by month: the column reaches from the 10th to the 90th percentile, the line in it is the mean. The colour is the temperature. Below, the hot days of every year.</p>
<div class="climates four">{"".join(climate)}</div>
<details class="nums"><summary>The monthly values as a table</summary>{monthly}</details></section>
<section><h2>Temperature before the samples</h2>
<p class="wide-text">Median over the samples, with the middle half in brackets. These values cover all samples, not only those in the 156 estimates.</p>
{before}</section>
<section><h2>Samples and donors by year</h2><div class="cols3 years">{"".join(years)}</div></section>
<section><h2>Age and abstinence</h2><p class="wide-text">Median, with the middle half in brackets.</p>{donors}
<p class="file"><a href="../data/cohort_summary.json">All numbers of this page as JSON</a></p></section>
"""
    return frame("cohort/", "Cities, samples and weather", "Samples, donors, age, abstinence and daily maximum temperature in Wuhan, Chongqing, Wenzhou and Xiamen, by month and by year.", body)


# Upper end of the scale of each measure. Percentages run to 100.
TOP = {"mL": (6, "mL"), "x10^6/mL": (120, "million/mL"), "x10^6 per ejaculate": (500, "million"), "percentage points": (100, "% of sperm")}


def page_baseline() -> str:
    order = ["volume", "sc_pre", "tsc", "pr_pre", "im_pre", "sc_post", "pr_post", "np_post"]
    n = {c: next(iter({r["n"] for r in baseline["rows"] if r["cohort"] == c})) for c in CITIES}
    parts = []
    for stage, title in (("pre", "Before freezing"), ("post", "After thawing")):
        rows = []
        for m in [x for x in order if MEASURES[x][2] == stage]:
            for i, c in enumerate(CITIES):
                r = SD[(c, m)]
                top, unit = TOP[r["native_unit"]]
                name = MEASURES[m][0] if i == 0 else f'<span class="vh">{MEASURES[m][0]}</span>'
                g = (f'<span class="ci" style="--min:0;--max:{top}" aria-hidden="true"><i class="box sig {CITY_CLASS[c]}" style="--lo:{r["p25"]};--hi:{r["p75"]};--b:{r["median"]}"></i></span>'
                     + (f'<span class="ends" aria-hidden="true"><i>0</i><i>{top} {unit}</i></span>' if i else ""))
                rows.append(
                    f'<tr class="{"first" if i == 0 else "second"}"><th scope="row">{name}</th><td class="b0">{city(c)}</td><td class="g b1">{g}</td><td class="num b2">{plain(r["median"])}</td><td class="num b3">{plain(r["p25"])} to {plain(r["p75"])}</td>'
                    f'<td class="num b4">{plain(r["mean"])}</td><td class="num b5">{plain(r["sd"])}</td></tr>'
                )
        parts.append(
            f'<section><h2>{title}</h2><table class="t base"><caption class="vh">{title}: median, middle half, mean and standard deviation</caption><thead><tr><th scope="col">Measure</th><th scope="col">City</th><th scope="col" class="g"><span class="vh">Range</span></th>'
            f'<th scope="col" class="num">Median</th><th scope="col" class="num">Middle half</th><th scope="col" class="num">Mean</th><th scope="col" class="num">1 SD</th></tr></thead><tbody>{"".join(rows)}</tbody></table></section>'
        )
    body = f"""
<div class="title"><h1>The semen measures in both cities</h1>
<p class="lead">{count(n["Wuhan"])} samples from Wuhan and {count(n["Chongqing"])} from Chongqing for which every measure is known. The box holds the middle half of the samples, the line in it is the median. One standard deviation (SD) is the unit of the estimates on the other pages.</p></div>
{"".join(parts)}
<p class="file"><a href="../data/baseline_table.json">These numbers as JSON</a></p>
"""
    return frame("baseline/", "Semen measures in Wuhan and Chongqing", "Median, middle half, mean and standard deviation of semen volume, sperm count, concentration and motility before freezing and after thawing.", body)


def page_provenance() -> str:
    entries = provenance["entries"]
    done = sum(x["script"] is not None for x in entries)
    name = lambda f: f.replace("_", " ").replace("Figure", "Figure ").replace("  ", " ").replace("Supplementary Figure ", "Supplementary figure\u00a0")
    rows = [[name(x["figure_id"]), f'<code>{e(x["script"])}</code>' if x["script"] else e(x["unresolved_reason"]), "<br>".join(f"<code>{e(f)}</code>" for f in x["input_files"]) or "–"] for x in entries]
    body = f"""
<div class="title"><h1>The figures of the article and their scripts</h1>
<p class="lead">For {done} of {len(entries)} figures the script is archived. Input tables with records of single donors are not public.</p></div>
{table([("Figure", ""), ("Script", ""), ("Input tables", "")], rows, "figs", '<span class="vh">Figures, scripts and input tables</span>')}
<p class="file"><a href="../data/provenance_manifest.json">This list as JSON</a></p>
"""
    return frame("provenance/", "Figures and scripts", "The 15 figures of the article on heat and donor sperm, with the script and the input tables of each.", body)


def page_missing() -> str:
    links = "".join(f'<li><a href="{BASE}/{p}">{t}</a></li>' for p, t in [("", "Heat in the 90 days before a sperm donation")] + PAGES)
    body = f'<div class="title"><h1>This page does not exist</h1><p class="lead">The address may have a typing error. These pages are there:</p></div><ul class="plain">{links}</ul>'
    return frame("", "Page not found", "This address does not exist on the pages about heat and donor sperm.", body, absolute=True)


PAGES_OUT = {
    "index.html": page_home,
    "exposure/index.html": page_exposure,
    "interaction/index.html": page_interaction,
    "sensitivity/index.html": page_sensitivity,
    "cohort/index.html": page_cohort,
    "baseline/index.html": page_baseline,
    "provenance/index.html": page_provenance,
    "404.html": page_missing,
}


def build() -> None:
    # Files are written in place; a fresh checkout has no web/out, so nothing old can be left in a published build.
    shutil.copytree(SRC, OUT / "assets", dirs_exist_ok=True)
    (OUT / "data").mkdir(exist_ok=True)
    for f in sorted(DATA.glob("*.json")):
        shutil.copy2(f, OUT / "data" / f.name)
    for name, make in PAGES_OUT.items():
        target = OUT / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(make(), encoding="utf-8")
    (OUT / ".nojekyll").write_text("")
    print(f"{len(PAGES_OUT)} pages written to {OUT.relative_to(ROOT)}, base path '{BASE or '/'}'")


if __name__ == "__main__":
    build()
