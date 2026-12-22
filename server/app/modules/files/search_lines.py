"""Which lines of a file a search answers (plan 009 D5.7): the lines that hold the most of the searched terms.

PostgreSQL decides which files match (`websearch_to_tsquery`); this module finds the lines to show in the same words.
"""

import re

from app.shared.text import split_lines

LINES_PER_FILE = 3
MAX_TERMS = 16  # a query of 200 characters may hold 100 words; the first ones pick the lines
TERM = re.compile(r'(-?)(?:"([^"]*)"?|([^\s"]+))')
EDGES = re.compile(r"^[\W_]+|[\W_]+$")  # "ack," asks for ack


def search_terms(query: str) -> list[str]:
    """Each quoted phrase is one term, each other word is one; what follows `-` and the word `or` are left out."""
    terms: list[str] = []
    for minus, phrase, word in TERM.findall(query):
        term = EDGES.sub("", " ".join((phrase or word).lower().split()))
        if minus or not term or (word and term == "or"):
            continue
        if term not in terms:
            terms.append(term)
    return terms[:MAX_TERMS]


class _Term:
    """A term where no letter or digit is glued to it; an underscore separates words, as in PostgreSQL. The plain search
    for its first word goes first: an expression alone costs ten times more on a line without it."""

    def __init__(self, term: str) -> None:
        self.first, *others = term.split()
        self.rest = re.compile("".join(rf"\s+{re.escape(word)}" for word in others) + r"(?![^\W_])")

    def is_in(self, lowered: str) -> bool:
        start = lowered.find(self.first)
        while start >= 0:
            end = start + len(self.first)
            if not (start and lowered[start - 1].isalnum()) and self.rest.match(lowered, end):
                return True
            start = lowered.find(self.first, end)
        return False


def best_lines(text: str, terms: list[str], limit: int = LINES_PER_FILE) -> list[tuple[int, str]]:
    """At most `limit` (number, line) pairs in line order: those with the most different terms, the earlier ones first
    among equals. When no line holds a whole term, any line that contains one of them as a part."""
    whole = text.lower()
    looked_for = [found for found in map(_Term, terms) if found.first in whole]
    if not looked_for:
        return []
    scored: list[tuple[int, int, str]] = []
    parts: list[tuple[int, str]] = []
    for number, line in enumerate(split_lines(text), start=1):
        lowered = line.lower()
        if score := sum(term.is_in(lowered) for term in looked_for):
            scored.append((score, number, line))
        elif len(parts) < limit and any(term in lowered for term in terms):
            parts.append((number, line))
    best = sorted(scored, key=lambda s: (-s[0], s[1]))[:limit]
    return [(number, line) for _, number, line in sorted(best, key=lambda s: s[1])] or parts
