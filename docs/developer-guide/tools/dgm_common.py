"""Shared pieces of the diagram renderers: bilingual text, escaping, arrow markers.

A label may hold `«English‖Tiếng Việt»`; it becomes two <text> elements with `lang` attributes, and the page's CSS
shows the one of the chosen language. Everything else is plain text (escaped).
"""
from __future__ import annotations

import re
from html import escape, unescape

BILINGUAL = re.compile(r"«(.*?)‖(.*?)»", re.DOTALL)
COLORS = ("ink", "muted", "dev", "test", "pass", "fail", "wait", "hub")


def variants(label: str) -> list[tuple[str | None, str]]:
    """[(None, text)] for a plain label, [("en", …), ("vi", …)] when it holds a bilingual part."""
    if not BILINGUAL.search(label):
        return [(None, label)]
    return [("en", BILINGUAL.sub(lambda m: m.group(1), label)), ("vi", BILINGUAL.sub(lambda m: m.group(2), label))]


def text(x: float, y: float, label: str, cls: str, anchor: str = "middle") -> str:
    """One label, possibly in two languages and several lines (`\\n`)."""
    out = []
    for lang, value in variants(label):
        lang_attr = f' lang="{lang}"' if lang else ""
        lines = value.split("\\n")
        spans = "".join(
            f'<tspan x="{x:.1f}" dy="{0 if i == 0 else 1.25}em">{escape(line)}</tspan>' for i, line in enumerate(lines)
        )
        out.append(f'<text class="{cls}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{lang_attr}>{spans}</text>')
    return "".join(out)


def line_count(label: str) -> int:
    return max(len(value.split("\\n")) for _, value in variants(label))


def markers(uid: str) -> str:
    """One arrow head per colour, ids prefixed by the diagram id so several SVGs live on one page."""
    heads = "".join(
        f'<marker id="{uid}-a-{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9 z" class="d-head {c}"/></marker>'
        for c in COLORS
    )
    return f"<defs>{heads}</defs>"


def parse_quoted(rest: str) -> list[str]:
    """The double-quoted strings of a DSL line, in order."""
    return re.findall(r'"((?:[^"\\]|\\.)*)"', rest)


def color_of(rest: str, default: str = "ink") -> str:
    found = re.search(r"\{(\w+)\}", rest)
    return found.group(1) if found and found.group(1) in COLORS else default


def svg_open(uid: str, width: float, height: float, title: str) -> str:
    label = escape(unescape(variants(title)[0][1]), quote=True) if title else "diagram"
    return (f'<svg class="dgm" id="{uid}" viewBox="0 0 {width:.0f} {height:.0f}" role="img" aria-label="{label}" '
            f'preserveAspectRatio="xMidYMin meet" style="max-width:{width:.0f}px">{markers(uid)}')
