"""Sequence diagrams from a small line-based language (see docs/developer-guide/README.md).

    actor cli "devhub CLI" dev
    actor srv "dev-hub server" hub
    cli -> srv : POST /register
    srv --> cli : client_id {pass}
    cli -> cli : open browser
    note cli srv : "«English‖Tiếng Việt»"
    phase "1 · sign in"

Arrows: `->` call, `-->` answer (dashed). Actor styles: plain, dev, test, hub, soft.
"""
from __future__ import annotations

import re

from dgm_common import color_of, line_count, parse_quoted, svg_open, text, variants

MESSAGE = re.compile(r"^(\w+)\s*(-->|->)\s*(\w+)\s*:\s*(.*)$")
GAP = 170.0
LEFT = 90.0
HEAD_H = 46.0
ROW = 38.0


def render_seq(uid: str, source: str, title: str) -> str:
    actors: list[tuple[str, str, str]] = []
    steps: list[tuple[str, ...]] = []
    gap = GAP
    for raw in source.strip().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        if word == "gap":
            gap = float(rest)
        elif word == "actor":
            aid = rest.split()[0]
            label = parse_quoted(rest)[0]
            style = rest.rsplit('"', 1)[-1].split()
            actors.append((aid, label, style[0] if style else "plain"))
        elif word == "note":
            ids = rest.split('"')[0].split()
            steps.append(("note", ids[0], ids[-1], parse_quoted(rest)[0]))
        elif word == "phase":
            steps.append(("phase", parse_quoted(rest)[0]))
        else:
            m = MESSAGE.match(line)
            if not m:
                raise ValueError(f"diagram {uid}: cannot read '{line}'")
            a, arrow, b, label = m.groups()
            color = color_of(label, "ink")
            label = re.sub(r"\s*\{\w+\}\s*$", "", label).strip().strip('"')
            steps.append(("msg", a, arrow, b, label, color))
    xs = {aid: LEFT + i * gap for i, (aid, _, _) in enumerate(actors)}
    width = LEFT * 2 + gap * (len(actors) - 1)
    for step in steps:  # a self-message label starts right of its actor and may run past the last one
        if step[0] == "msg" and step[1] == step[3]:
            longest = max(len(v) for _, v in variants(step[4]))
            width = max(width, xs[step[1]] + 42 + longest * 7.0 + 12)
    body: list[str] = []
    y = HEAD_H + 34
    for step in steps:
        if step[0] == "phase":
            y += 6
            body.append(f'<line class="d-phase" x1="12" x2="{width - 12}" y1="{y}" y2="{y}"/>')
            body.append(f'<g class="d-phase-g">{text(16, y - 6, step[1], "d-phase-t", "start")}</g>')
            y += ROW * 0.7
        elif step[0] == "note":
            _, a, b, label = step
            x1, x2 = sorted((xs[a], xs[b]))
            x1, x2 = x1 - 70, x2 + 70
            h = 12 + line_count(label) * 15
            body.append(f'<rect class="d-notebox" x="{x1}" y="{y - 14}" width="{x2 - x1}" height="{h}" rx="2"/>')
            body.append(text((x1 + x2) / 2, y + 2, label, "d-note"))
            y += h + 12
        else:
            _, a, arrow, b, label, color = step
            dashed = " dashed" if arrow == "-->" else ""
            extra = (line_count(label) - 1) * 14
            y += extra
            if a == b:
                x = xs[a]
                body.append(f'<path class="d-edge {color}{dashed}" d="M{x},{y} L{x + 34},{y} L{x + 34},{y + 16} '
                            f'L{x + 4},{y + 16}" marker-end="url(#{uid}-a-{color})"/>')
                body.append(text(x + 42, y + 4 - extra, label, f"d-msg {color}", "start"))
                y += 16
            else:
                x1, x2 = xs[a], xs[b]
                pad = 5 if x2 > x1 else -5
                body.append(f'<line class="d-edge {color}{dashed}" x1="{x1 + pad}" y1="{y}" x2="{x2 - pad}" '
                            f'y2="{y}" marker-end="url(#{uid}-a-{color})"/>')
                body.append(text((x1 + x2) / 2, y - 7 - extra, label, f"d-msg {color}"))
            y += ROW
    height = y + 14
    heads = []
    for aid, label, style in actors:
        x = xs[aid]
        heads.append(f'<line class="d-life" x1="{x}" x2="{x}" y1="{HEAD_H + 10}" y2="{height - 8}"/>')
        w = min(gap - 14, 156)
        heads.append(f'<g class="d-box {style}"><rect x="{x - w / 2}" y="10" width="{w}" height="{HEAD_H - 4}" rx="2"/>'
                     + (f'<rect class="d-bar" x="{x - w / 2}" y="10" width="4" height="{HEAD_H - 4}"/>'
                        if style in ("dev", "test") else "")
                     + text(x, 10 + (HEAD_H - 4) / 2 + 4 - (line_count(label) - 1) * 8, label, "d-title") + "</g>")
    return svg_open(uid, width, height, title) + "".join(heads) + "".join(body) + "</svg>"
