"""Box-and-arrow diagrams from a small line-based language (see docs/developer-guide/README.md).

    size 960 420
    zone vps 300 20 640 380 "VPS · compose.yaml"
    box cli 20 60 200 70 dev "Claude Code" "plugin + MCP"
    edge cli.r -> proxy.l : MCP {dev}
    edge a --> b : "dashed" {muted}
    pill p 40 300 "r14 → build → run" pass

Box styles: plain, dev, test, hub (black), soft, pass, fail, wait, ghost. Edge anchors: .l .r .t .b, optionally
with a fraction along the side (`a.r30` = 30 % down the right side); without anchors the sides facing each other.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from dgm_common import color_of, line_count, parse_quoted, svg_open, text

EDGE = re.compile(r"^(\w+)(?:\.([lrtb])(\d+)?)?\s*(<?-->?|<?->|<?==>)\s*(\w+)(?:\.([lrtb])(\d+)?)?\s*(?::\s*(.*))?$")


@dataclass
class Box:
    x: float
    y: float
    w: float
    h: float

    def point(self, side: str, frac: float | None) -> tuple[float, float]:
        f = 0.5 if frac is None else frac
        return {
            "l": (self.x, self.y + self.h * f), "r": (self.x + self.w, self.y + self.h * f),
            "t": (self.x + self.w * f, self.y), "b": (self.x + self.w * f, self.y + self.h),
        }[side]


def _facing(a: Box, b: Box) -> tuple[str, str]:
    ax, ay, bx, by = a.x + a.w / 2, a.y + a.h / 2, b.x + b.w / 2, b.y + b.h / 2
    overlap_y = min(a.y + a.h, b.y + b.h) - max(a.y, b.y)
    overlap_x = min(a.x + a.w, b.x + b.w) - max(a.x, b.x)
    if overlap_y > 10 or (overlap_x <= 10 and abs(bx - ax) >= abs(by - ay)):
        return ("r", "l") if bx > ax else ("l", "r")
    return ("b", "t") if by > ay else ("t", "b")


def _path(p1: tuple[float, float], s1: str, p2: tuple[float, float], s2: str) -> tuple[str, tuple[float, float], str | bool]:
    """Orthogonal path between two side points, the point where its label goes, and whether that spot is on a
    vertical segment (the label then sits to the right of the line instead of on it)."""
    (x1, y1), (x2, y2) = p1, p2
    horizontal = s1 in "lr"
    if s1 == s2:  # same side: a U around both boxes
        if s1 in "tb":
            y = (max(y1, y2) + 26) if s1 == "b" else (min(y1, y2) - 26)
            return f"M{x1},{y1} L{x1},{y} L{x2},{y} L{x2},{y2}", ((x1 + x2) / 2, y), False
        x = (max(x1, x2) + 26) if s1 == "r" else (min(x1, x2) - 26)
        return f"M{x1},{y1} L{x},{y1} L{x},{y2} L{x2},{y2}", (x, (y1 + y2) / 2), "right" if s1 == "r" else "left"
    if horizontal and s2 in "lr":
        if abs(y1 - y2) < 1:
            return f"M{x1},{y1} L{x2},{y2}", ((x1 + x2) / 2, y1), False
        mx = (x1 + x2) / 2
        return f"M{x1},{y1} L{mx},{y1} L{mx},{y2} L{x2},{y2}", (mx, (y1 + y2) / 2), "right"
    if not horizontal and s2 in "tb":
        if abs(x1 - x2) < 1:
            return f"M{x1},{y1} L{x2},{y2}", (x1, (y1 + y2) / 2), "right"
        my = (y1 + y2) / 2
        return f"M{x1},{y1} L{x1},{my} L{x2},{my} L{x2},{y2}", ((x1 + x2) / 2, my), False
    if horizontal:  # side → top/bottom: one elbow
        return f"M{x1},{y1} L{x2},{y1} L{x2},{y2}", ((x1 + x2) / 2, y1), False
    return f"M{x1},{y1} L{x1},{y2} L{x2},{y2}", ((x1 + x2) / 2, y2), False


def _box(uid: str, bid: str, box: Box, style: str, labels: list[str]) -> str:
    title = labels[0] if labels else ""
    subs = labels[1:]
    parts = [f'<g class="d-box {style}" data-id="{bid}">',
             f'<rect x="{box.x}" y="{box.y}" width="{box.w}" height="{box.h}" rx="2"/>']
    if style in ("dev", "test", "pass", "fail", "wait"):
        parts.append(f'<rect class="d-bar" x="{box.x}" y="{box.y}" width="4" height="{box.h}"/>')
    if style == "hub":
        parts.append(f'<rect class="d-sq dev" x="{box.x + box.w - 26}" y="{box.y + 8}" width="7" height="7"/>'
                     f'<rect class="d-sq test" x="{box.x + box.w - 16}" y="{box.y + 8}" width="7" height="7"/>')
    lines = line_count(title) + sum(line_count(s) for s in subs)
    cy = box.y + box.h / 2 - (lines - 1) * 8.5 + 4
    parts.append(text(box.x + box.w / 2, cy, title, "d-title"))
    cy += line_count(title) * 17
    for sub in subs:
        parts.append(text(box.x + box.w / 2, cy, sub, "d-sub"))
        cy += line_count(sub) * 15
    parts.append("</g>")
    return "".join(parts)


def render_flow(uid: str, source: str, title: str) -> str:
    width, height = 960.0, 400.0
    boxes: dict[str, Box] = {}
    back: list[str] = []
    front: list[str] = []
    edges: list[str] = []
    for raw in source.strip().splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        if word == "size":
            width, height = (float(v) for v in rest.split()[:2])
        elif word in ("box", "zone", "pill"):
            head = rest.split('"')[0].split()
            labels = parse_quoted(rest)
            tail = rest.rsplit('"', 1)[-1].split() if '"' in rest else []
            if word == "pill":
                pid, x, y = head[0], float(head[1]), float(head[2])
                style = tail[0] if tail else "plain"
                w = max(60.0, 7.4 * max(len(v) for v in re.split(r"[«‖»]", labels[0]) if v) + 24)
                front.append(f'<g class="d-pill {style}"><rect x="{x}" y="{y}" width="{w:.0f}" height="22" rx="2"/>'
                             + text(x + w / 2, y + 15, labels[0], "d-pill-t") + "</g>")
                boxes[pid] = Box(x, y, w, 22)
                continue
            bid, x, y, w, h = head[0], *(float(v) for v in head[1:5])
            boxes[bid] = Box(x, y, w, h)
            if word == "zone":
                style = tail[0] if tail else "plain"
                back.append(f'<g class="d-zone {style}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2"/>'
                            + text(x + 10, y + 17, labels[0] if labels else "", "d-zone-t", "start") + "</g>")
            else:
                style = head[5] if len(head) > 5 else "plain"
                front.append(_box(uid, bid, boxes[bid], style, labels))
        elif word == "note":
            head, tail = rest.split('"')[0].split(), rest.rsplit('"', 1)[-1].split()
            anchor = head[2] if len(head) > 2 else (tail[0] if tail else "middle")  # before or after the text
            front.append(text(float(head[0]), float(head[1]), parse_quoted(rest)[0], "d-note", anchor))
        elif word == "edge":
            edges.append(rest)
    for rest in edges:
        body = re.sub(r"\s*\{\w+\}\s*$", "", rest)
        m = EDGE.match(body.strip())
        if not m:
            raise ValueError(f"diagram {uid}: cannot read edge '{rest}'")
        a, sa, fa, arrow, b, sb, fb, label = m.groups()
        auto = _facing(boxes[a], boxes[b])
        sa, sb = sa or auto[0], sb or auto[1]
        p1 = boxes[a].point(sa, int(fa) / 100 if fa else None)
        p2 = boxes[b].point(sb, int(fb) / 100 if fb else None)
        d, (lx, ly), vertical = _path(p1, sa, p2, sb)
        color = color_of(rest, "muted")
        dashed = " dashed" if "--" in arrow else ""
        thick = " thick" if "==" in arrow else ""
        start = f' marker-start="url(#{uid}-a-{color})"' if arrow.startswith("<") else ""
        end = f' marker-end="url(#{uid}-a-{color})"' if arrow.endswith(">") else ""
        back.append(f'<path class="d-edge {color}{dashed}{thick}" d="{d}"{start}{end}/>')
        if label:
            label = label.strip().strip('"')
            if vertical == "left":
                spot = text(lx - 7, ly + 4, label, "d-edge-t " + color, "end")
            elif vertical:
                spot = text(lx + 7, ly + 4, label, "d-edge-t " + color, "start")
            else:
                spot = text(lx, ly - 6, label, "d-edge-t " + color)
            front.append(f'<g class="d-elabel">{spot}</g>')
    return svg_open(uid, width, height, title) + "".join(back) + "".join(front) + "</svg>"
