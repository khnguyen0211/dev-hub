"""Builds the dev-hub developer guide into one self-contained HTML file (standard library only).

    python docs/developer-guide/tools/build.py

Reads src/shell.html, src/style.css, src/app.js and src/sections/*.html; renders every <dgm> block to inline SVG
(dgm_flow.py, dgm_seq.py); turns «English‖Tiếng Việt» into two spans with `lang`; embeds the IBM Plex fonts from
web/node_modules/@fontsource when they are installed (system fonts otherwise); writes dev-hub-developer-guide.html.
"""
from __future__ import annotations

import base64
import re
import subprocess
import sys
from datetime import date
from html import escape, unescape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dgm_common import BILINGUAL
from dgm_flow import render_flow
from dgm_seq import render_seq

GUIDE = Path(__file__).resolve().parents[1]
ROOT = GUIDE.parents[1]
SRC = GUIDE / "src"
OUT = GUIDE / "dev-hub-developer-guide.html"
FONTS = ROOT / "web" / "node_modules" / "@fontsource"
FONT_FILES = [  # (family, package, weight)
    ("IBM Plex Sans", "ibm-plex-sans", 400), ("IBM Plex Sans", "ibm-plex-sans", 500),
    ("IBM Plex Sans", "ibm-plex-sans", 600), ("IBM Plex Mono", "ibm-plex-mono", 400),
    ("IBM Plex Mono", "ibm-plex-mono", 500), ("IBM Plex Sans Condensed", "ibm-plex-sans-condensed", 500),
    ("IBM Plex Sans Condensed", "ibm-plex-sans-condensed", 600),
]
VI_RANGE = "U+0102-0103,U+0110-0111,U+0128-0129,U+0168-0169,U+01A0-01A1,U+01AF-01B0,U+0300-0301,U+0303-0304," \
           "U+0308-0309,U+0323,U+0329,U+1EA0-1EF9,U+20AB"
DGM = re.compile(r'<dgm kind="(flow|seq)"(?: title="([^"]*)")?>(.*?)</dgm>', re.DOTALL)
SECTION = re.compile(r'<section id="([\w-]+)" data-title="([^"]*)" data-group="([^"]*)"')
SUBHEAD = re.compile(r'<h3 id="([\w-]+)">(.*?)</h3>', re.DOTALL)
TAG = re.compile(r"<[^>]+>")


def font_faces() -> str:
    faces = []
    for family, package, weight in FONT_FILES:
        for subset, extra in (("latin", ""), ("vietnamese", f"unicode-range:{VI_RANGE};")):
            path = FONTS / package / "files" / f"{package}-{subset}-{weight}-normal.woff2"
            if not path.is_file():
                print(f"note: {path.name} not found (run `npm ci` in web/); the guide falls back to system fonts")
                return ""
            data = base64.b64encode(path.read_bytes()).decode()
            faces.append(f"@font-face{{font-family:'{family}';font-style:normal;font-weight:{weight};"
                         f"font-display:swap;src:url(data:font/woff2;base64,{data}) format('woff2');{extra}}}")
    return "\n".join(faces)


def render_diagrams(html: str, counter: list[int]) -> str:
    def one(m: re.Match[str]) -> str:
        counter[0] += 1
        uid = f"d{counter[0]}"
        kind, title, body = m.group(1), m.group(2) or "", m.group(3)
        svg = render_flow(uid, body, title) if kind == "flow" else render_seq(uid, body, title)
        caption = f'<figcaption><span class="fig-n">FIG {counter[0]:02d}</span>{title}</figcaption>' if title else ""
        zoom = ('<button class="fig-zoom" type="button" aria-label="Enlarge diagram" data-zoom>'
                '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M2 6V2h4M14 6V2h-4M2 10v4h4M14 10v4h-4"/></svg>'
                "</button>")
        return f'<figure class="fig">{zoom}<div class="fig-body">{svg}</div>{caption}</figure>'

    return DGM.sub(one, html)


def bilingual(html: str) -> str:
    return BILINGUAL.sub(lambda m: f'<span lang="en">{m.group(1)}</span><span lang="vi">{m.group(2)}</span>', html)


TIER = re.compile(r'<span class="tier[^"]*">.*?</span>', re.DOTALL)


def nav_label(raw: str) -> str:
    return bilingual(escape(unescape(TAG.sub("", TIER.sub("", raw)).strip()), quote=False))


def strip_section_attrs(html: str) -> str:
    """The nav already used data-title and data-group; drop them so no bilingual span lands inside an attribute."""
    return SECTION.sub(lambda m: f'<section id="{m.group(1)}"', html)


def build_nav(sections: list[str]) -> str:
    groups: dict[str, list[str]] = {}
    chunks = [c for html in sections for c in re.split(r"(?=<section id=)", html) if c.strip()]
    for html in chunks:
        m = SECTION.search(html)
        if not m:
            continue
        sid, title, group = m.groups()
        subs = "".join(f'<li><a href="#{hid}" data-sub>{nav_label(label)}</a></li>'
                       for hid, label in SUBHEAD.findall(html))
        num = f'<span class="nav-n">{sum(len(items) for items in groups.values()):02d}</span>'
        item = (f'<li class="nav-sec"><a href="#{sid}" data-sec>{num}<span>{nav_label(title)}</span></a>'
                f'<ul class="nav-subs">{subs}</ul></li>')
        groups.setdefault(group, []).append(item)
    return "".join(f'<div class="nav-group"><p class="nav-gt">{nav_label(g)}</p><ul>{"".join(items)}</ul></div>'
                   for g, items in groups.items())


def git(*args: str) -> str:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")  # noqa: S603, S607 - fixed git command
    return done.stdout.strip()


def main() -> int:
    sections = [p.read_text(encoding="utf-8") for p in sorted((SRC / "sections").glob("*.html"))]
    counter = [0]
    content = "\n".join(render_diagrams(strip_section_attrs(s), counter) for s in sections)
    shell = (SRC / "shell.html").read_text(encoding="utf-8")
    page = (shell.replace("{{NAV}}", build_nav(sections))
            .replace("{{CONTENT}}", content)
            .replace("{{CSS}}", (SRC / "style.css").read_text(encoding="utf-8"))
            .replace("{{JS}}", (SRC / "app.js").read_text(encoding="utf-8"))
            .replace("{{COMMIT}}", git("rev-parse", "--short", "HEAD") or "unknown")
            .replace("{{BUILT}}", date.today().isoformat()))
    page = bilingual(page).replace("{{FONTS}}", font_faces())
    leftovers = [v for v in ("«", "‖", "»") if v in page]
    if leftovers:
        print(f"error: unmatched bilingual marks {leftovers} remain in the page", file=sys.stderr)
        return 1
    OUT.write_text(page, encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {len(sections)} sections, {counter[0]} diagrams, "
          f"{OUT.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
