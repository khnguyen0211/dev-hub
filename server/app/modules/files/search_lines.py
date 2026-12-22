"""Which lines of a file a search answers (plan 009 D5.7): the lines that hold the most of the searched terms.

PostgreSQL decides which files match (`websearch_to_tsquery`); this module finds the lines to show in the same words.
"""

import re

from app.shared.text import split_lines

LINES_PER_FILE = 3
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
    return terms


def _pattern(term: str) -> re.Pattern[str]:
    """The term where no letter or digit is glued to it; an underscore separates words, as in PostgreSQL."""
    words = r"\s+".join(re.escape(word) for word in term.split())
    return re.compile(rf"(?<![^\W_]){words}(?![^\W_])")


def best_lines(text: str, terms: list[str], limit: int = LINES_PER_FILE) -> list[tuple[int, str]]:
    """At most `limit` (number, line) pairs in line order: those with the most different terms, the earlier ones first
    among equals. When no line holds a whole term, any line that contains one of them as a part."""
    lines = [(number, line, line.lower()) for number, line in enumerate(split_lines(text), start=1)]
    patterns = [_pattern(term) for term in terms]
    scored = [(sum(p.search(lowered) is not None for p in patterns), number, line) for number, line, lowered in lines]
    best = sorted((s for s in scored if s[0]), key=lambda s: (-s[0], s[1]))[:limit]
    if best:
        return [(number, line) for _, number, line in sorted(best, key=lambda s: s[1])]
    return [(number, line) for number, line, lowered in lines if any(term in lowered for term in terms)][:limit]
