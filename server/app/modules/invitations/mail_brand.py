"""The DevHub brand as an e-mail can carry it (ADR 0024): the name and the Baton mark, with no image and no web font.

A mail client draws no SVG and loads no font here, and the template loads no image (plan 008), so the mark is a table of
coloured cells, one per pixel run, and the name is two bold system-font words in the two colours of the mark. The shape
is the Baton of the web (`web/src/components/layout/BrandMark.tsx`) at one pixel per unit. Outlook on Windows draws rows
of one pixel badly, so it gets the name alone. No I/O.
"""

from itertools import groupby

PRODUCT_NAME = "DevHub"

# d: the dev leg (teal), t: the test leg (orange), i: the baton (ink), .: nothing.
MARK_PIXELS = (
    "..dddd..................",
    ".dddddd.................",
    "dddddddd................",
    "dddddddd................",
    "dddddddd................",
    "dddddddd..........tttt..",
    "dddddddd.........tttttt.",
    "dddddddd........tiiiittt",
    "dddddddd.......iiiiiiitt",
    "dddddddd.....iiiiiiiiitt",
    "dddddddd...iiiiiiiiiiitt",
    "dddddddd.iiiiiiiiiiiittt",
    "dddddddiiiiiiiiiiiittttt",
    "dddddiiiiiiiiiiiittttttt",
    "dddiiiiiiiiiiii.tttttttt",
    "ddiiiiiiiiiii...tttttttt",
    "ddiiiiiiiii.....tttttttt",
    "ddiiiiiii.......tttttttt",
    "dddiiiid........tttttttt",
    ".dddddd.........tttttttt",
    "..dddd..........tttttttt",
    "................tttttttt",
    "................tttttttt",
    "................tttttttt",
    ".................tttttt.",
    "..................tttt..",
)
# pixel -> (CSS class, light colour, colour on a dark client)
INKS = {
    "d": ("cdev", "#0A7C83", "#45C7C3"),
    "t": ("ctest", "#C24A17", "#FF8048"),
    "i": ("cink", "#16171A", "#ECEAE3"),
}
# Goes inside the template's `prefers-color-scheme: dark` block.
DARK_RULES = "".join(f".{name}{{background:{dark}!important}}" for name, _, dark in INKS.values()) + (
    f".mdev{{color:{INKS['d'][2]}!important}}.mhub{{color:{INKS['t'][2]}!important}}"
)


def _cells(row: str, height: int) -> str:
    """One table row: each run of one colour is one cell spanning its pixels."""
    cells = ""
    for pixel, run in groupby(row):
        span = f'<td colspan="{len(list(run))}" height="{height}"'
        if pixel in INKS:
            name, light, _ = INKS[pixel]
            span += f' class="{name}" bgcolor="{light}"'
        cells += span + "></td>"
    return f"<tr>{cells}</tr>"


def _mark() -> str:
    width = len(MARK_PIXELS[0])
    # The first row fixes one pixel per column, so a colspan has a width to span.
    columns = "<tr>" + '<td width="1" height="0"></td>' * width + "</tr>"
    rows = "".join(_cells(row, len(list(same))) for row, same in groupby(MARK_PIXELS))
    return (
        f'<table role="presentation" aria-hidden="true" cellpadding="0" cellspacing="0" width="{width}" '
        f'style="border-collapse:collapse;font-size:0;line-height:0">{columns}{rows}</table>'
    )


def mail_lockup() -> str:
    """The head of an HTML mail: the mark, then the name."""
    return (
        '<table role="presentation" cellpadding="0" cellspacing="0" style="margin:0 0 20px"><tr>'
        f'<!--[if !mso]><!--><td style="padding-right:9px;vertical-align:middle">{_mark()}</td><!--<![endif]-->'
        "<td style=\"vertical-align:middle;font:900 21px/1 'Arial Black',Arial,Helvetica,sans-serif;"
        'letter-spacing:-.03em">'
        f'<span class="mdev" style="color:{INKS["d"][1]}">Dev</span>'
        f'<span class="mhub" style="color:{INKS["t"][1]}">Hub</span></td></tr></table>'
    )
