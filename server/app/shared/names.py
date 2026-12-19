"""Names: the one comparison of folder and file names (plan 005 D10.4, check R8).

Two names are the same when their `name_key` is equal: Unicode NFC (so a precomposed and a decomposed `é` agree)
then casefold (so `Logs`, `LOGS` and `logs` agree, and `ß` matches `SS`). Windows and macOS treat such names as one,
so dev-hub refuses a second spelling instead of letting a pull overwrite one file with another. The key is stored as
`path_key` beside every folder and file path; migration 0005 holds a copy of these lines (a migration never imports
app code).
"""

import unicodedata
from dataclasses import dataclass


def name_key(path: str) -> str:
    return unicodedata.normalize("NFC", path).casefold()


@dataclass(frozen=True, slots=True)
class Entry:
    """A folder or a live file of a project, as `names check` and migration 0005 read them."""

    project: str
    path: str
    kind: str  # "folder" | "file"

    def label(self) -> str:
        return f"{self.path}/ ({self.kind})" if self.kind == "folder" else f"{self.path} ({self.kind})"


def find_name_clashes(entries: list[Entry]) -> list[tuple[Entry, Entry]]:
    """Pairs that share one key in one project: two spellings of a folder or file, or a folder and a file with one
    name (folders and files share one key space, D3). The project root (path "") is never compared. Each extra entry
    of a group is paired with the first one seen, in input order."""
    first: dict[tuple[str, str], Entry] = {}
    clashes: list[tuple[Entry, Entry]] = []
    for entry in entries:
        if entry.path == "":
            continue
        key = (entry.project, name_key(entry.path))
        seen = first.setdefault(key, entry)
        if seen is not entry:
            clashes.append((seen, entry))
    return clashes
