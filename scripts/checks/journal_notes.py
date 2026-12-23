"""What a journal entry says was not verified, as single items, so that each one can be asked for its open point.

People write it in many ways: after a colon, inside a line after what was verified, as a bullet with bullets under it, as a
numbered list, under a heading, with other words ("not run"). What the reader of this file misses is forgotten in silence, so
it takes a line too many rather than one too few. The words in the middle of a sentence are prose, not a list; a note inside
quotes or backticks is an example.
"""

from __future__ import annotations

import re

_STATES = r"(?:verified|tested|tried|run|checked|measured)"
_WORDS = rf"(?:not (?:yet )?{_STATES}|un(?:verified|tested))\b"
_SENTENCE = rf"(?-i:(?:Not (?:yet )?{_STATES}|Un(?:verified|tested))\b)"
# At the start of a line (after a bullet, a number, a heading, bold), or a new sentence, or `…; not verified: x`.
NOTE = re.compile(rf"^\s*(?:[-*+]\s+|\d+[.)]\s+|#+\s+)?(?:\[[ x]\]\s+)?[*_]*(?P<a>{_WORDS})"
                  rf"|(?:(?<=[.;,!?)*_`—–])\s+|(?<=\())[*_]*(?P<b>{_SENTENCE}|{_WORDS}[^.:;]*:)", re.IGNORECASE)
# The words after what they are about: `iPhone: not verified.`, `a phone (not verified)`, a cell of a table. Then the line is the item.
AFTER = re.compile(rf"(?:[:|(]|\s[–—-])\s*[*_]*{_WORDS}[*_]*\s*(?=[.,;)|]|$)", re.IGNORECASE)
_TABLE_RULE = re.compile(r"^\s*\|[\s:|-]+$")
# What a pair of quotes or backticks holds is an example. A lone `"` after a number is an inch.
_QUOTED = re.compile(r"""(?<![\w"])"[^"]*"(?!\w)|`[^`]*`""")
_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")


def _parts(note: str) -> list[str]:
    """`Not verified (OP-6): a; b` → [`a OP-6`, `b OP-6`]; without a colon the whole sentence is one item."""
    label, colon, listed = note.partition(":")
    if not colon:
        rest = re.sub(rf"^{_WORDS}", "", note, flags=re.IGNORECASE)
        return [rest.strip()] if rest.strip(" .*_") else []
    shared = "".join(re.findall(r"OP-\d+", label))
    return [f"{part.strip()} {shared}".strip() for part in listed.split(";") if part.strip(" .*_")]


def _below(lines: list[str], heading: bool, depth: int, listed: bool) -> tuple[list[str], list[str]]:
    """(lines that go on with the sentence, items below it). `depth`: how far the note's own bullet is indented, -1 for none."""
    words: list[str] = []
    items: list[str] = []
    after_blank = False
    for line in lines:
        if line.startswith("#"):
            break
        if not line.strip():
            if not heading and (listed or words or items):
                break
            after_blank = True
            continue
        item = _ITEM.match(line)
        if item and not heading and (len(item.group(1)) <= depth or (depth < 0 and (listed or words))):
            break
        if item:
            items.append(line[item.end():].strip())
        elif items and not after_blank:
            items[-1] += " " + line.strip()
        elif heading:
            items.append(line.strip())
        else:
            words.append(line.strip())
        after_blank = False
    return words, items


def not_verified_items(text: str) -> list[str]:
    found: list[str] = []
    lines = text.splitlines()
    for number, line in enumerate(lines):
        plain = _QUOTED.sub(lambda quoted: "x" * len(quoted.group(0)), line)
        starts = [m.start("a") if m.group("a") else m.start("b") for m in NOTE.finditer(plain)]
        own = _ITEM.match(line)
        header = number + 1 < len(lines) and _TABLE_RULE.match(lines[number + 1])
        if AFTER.search(plain[:starts[0]] if starts else plain) and not header:
            item = _ITEM.sub("", line[:starts[0]] if starts else line).strip()
            more = [] if starts or line.lstrip().startswith("|") else _below(lines[number + 1:], False, len(own.group(1)) if own else -1, True)[0]
            found.append(" ".join([item, *more]))
        if not starts:
            continue
        notes = [line[start:end] for start, end in zip(starts, [*starts[1:], len(line)], strict=True)]
        heading = line.startswith("#")
        listed = bool(_parts(notes[-1]))
        words, items = _below(lines[number + 1:], heading, len(own.group(1)) if own else -1, listed)
        notes[-1] = " ".join([notes[-1], *words])
        for note in notes if not heading else []:
            found += _parts(note)
        found += items
    return found
