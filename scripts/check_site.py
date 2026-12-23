#!/usr/bin/env python3
"""Check the built pages in web/out (run scripts/build_site.py first).

Every page must ask search engines not to index it, have one main heading, a title and a description, load nothing from
another host, and link only to files that exist. Every number with a decimal point or a thousands separator must stand in
the aggregate JSON files.
"""

from __future__ import annotations

import json
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "out"
BASE = os.environ.get("SITE_BASE_PATH", os.environ.get("NEXT_PUBLIC_BASE_PATH", "")).rstrip("/")
PAGES = ["", "exposure/", "interaction/", "sensitivity/", "cohort/", "baseline/", "provenance/"]
VOID = {"meta", "link", "br", "img", "input", "wbr", "hr", "path"}
THRESHOLDS = {"0.05"}  # named in the text


class Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links, self.loads, self.ids, self.meta, self.h1, self.title, self.text, self.hidden, self.stack = [], [], set(), {}, 0, "", [], 0, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.ids.add(a.get("id"))
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag in ("script", "img") and a.get("src"):
            self.loads.append(a["src"])
        if tag == "link" and a.get("href") and a.get("rel") != "canonical":
            self.loads.append(a["href"])
        if tag == "meta":
            self.meta[a.get("name") or a.get("property")] = a.get("content", "")
        self.h1 += tag == "h1"
        if tag not in VOID:
            hide = a.get("aria-hidden") == "true" or tag in ("script", "style", "title")  # axes and drawings; their numbers stand in the tables
            self.stack.append((tag, hide))
            self.hidden += hide

    def handle_endtag(self, tag):
        while self.stack:
            t, hide = self.stack.pop()
            self.hidden -= hide
            if t == tag:
                break

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "title":
            self.title += data
        if not self.hidden:
            self.text.append(data)


def numbers(value):
    if isinstance(value, dict):
        for v in value.values():
            yield from numbers(v)
    elif isinstance(value, list):
        for v in value:
            yield from numbers(v)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        yield abs(float(value))
    elif isinstance(value, str) and re.fullmatch(r"-?\d+(\.\d+)?", value):
        yield abs(float(value))


def main() -> int:
    problems = []
    data = sorted({n for f in (ROOT / "web" / "public" / "data").glob("*.json") for n in numbers(json.loads(f.read_text(encoding="utf-8")))})
    checked = 0
    for name in PAGES + ["404.html"]:
        path = OUT / name / "index.html" if name != "404.html" else OUT / name
        if not path.is_file():
            problems.append(f"{name or '/'}: missing")
            continue
        page = Page()
        page.feed(path.read_text(encoding="utf-8"))
        say = lambda text: problems.append(f"{name or '/'}: {text}")
        if page.meta.get("robots") != "noindex, nofollow":
            say("not marked noindex, nofollow")
        if page.h1 != 1 or not page.title.strip() or not 40 <= len(page.meta.get("description") or "") < 160:
            say("needs one h1, a title and a description of 40 to 159 characters")
        for url in page.loads:
            if re.match(r"(https?:)?//", url):
                say(f"loads {url} from another host")
        for url in page.loads + page.links:
            if re.match(r"(https?:|mailto:)", url):
                continue
            url, _, anchor = url.split("?")[0].partition("#")
            if url.startswith("/"):
                if not url.startswith(BASE + "/"):
                    say(f"{url} is outside the base path")
                    continue
                target = OUT / url[len(BASE) + 1 :]
            else:
                target = path.parent / url
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                say(f"link to {url} leads nowhere")
            elif anchor and not url and anchor not in page.ids:
                say(f"no element #{anchor}")
        text = " ".join(page.text)
        for m in re.finditer(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+\.\d+)(?:e−(\d+))?", text):
            raw, power = m[1].replace(",", ""), m[2]
            digits = len(raw.partition(".")[2])
            value, half = float(raw), 0.5 * 10 ** -digits
            if power:
                value, half = value * 10 ** -int(power), half * 10 ** -int(power)
            checked += 1
            if m[0] not in THRESHOLDS and not any(abs(n - value) <= half * (1 + 1e-6) for n in data):
                say(f"{m[0]} is not in the aggregate JSON")
    for p in problems:
        print("FAIL", p)
    print(f"{len(PAGES) + 1} pages, {checked} numbers compared with the aggregate JSON, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
