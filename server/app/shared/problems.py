"""Problems: the reasons a request is refused, declared once with a cause and a fix (ADR 0014, plan 005 D2.2).

A `ProblemSpec` is a catalog entry: a stable snake_case code with a cause template (what is wrong and why) and a fix
template (the next step the caller can take now). A `Catalog` formats an entry into a `Problem` about one subject (a
path, a name, a field). Each module keeps its catalog in `modules/<module>/problems.py`; reasons shared by several
modules live in `COMMON` below. `tests/unit/test_problem_catalogs.py` finds every catalog, refuses duplicate codes and
formats every template, so a new entry is checked without editing the test.
"""

import string
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ProblemSpec:
    code: str  # snake_case, unique across every catalog; part of the contract once published
    cause: str  # str.format template: what is wrong and why, ends with "."
    fix: str  # str.format template: the exact next step, imperative, ends with "."

    def fields(self) -> set[str]:
        """The names of the values the two templates need."""
        return {name for text in (self.cause, self.fix) for _, name, _, _ in string.Formatter().parse(text) if name}


@dataclass(frozen=True, slots=True)
class Problem:
    code: str
    subject: str  # the path, name or field the problem is about; "" when none
    cause: str
    fix: str
    with_where: bool = False  # validation problems also carry `where`, their field before 0.3.0 (D4.1)

    def to_dict(self) -> dict[str, str]:
        """The REST item of `details.problems`: `message` is the cause (the field name older clients read)."""
        item = {"path": self.subject, "code": self.code, "message": self.cause, "fix": self.fix}
        if self.with_where:
            item["where"] = self.subject
        return item

    def line(self) -> str:
        """One line for the MCP text and the CLI: `- path [code]: cause Fix: fix`."""
        where = f"{self.subject} " if self.subject else ""
        return f"- {where}[{self.code}]: {self.cause} Fix: {self.fix}"


class Catalog:
    def __init__(self, name: str, *specs: ProblemSpec) -> None:
        self.name = name
        self._specs: dict[str, ProblemSpec] = {}
        for spec in specs:
            if spec.code in self._specs:
                raise ValueError(f"catalog {name}: the code {spec.code} is declared twice")
            self._specs[spec.code] = spec

    def specs(self) -> tuple[ProblemSpec, ...]:
        return tuple(self._specs.values())

    def spec(self, code: str) -> ProblemSpec:
        return self._specs[code]

    def problem(self, code: str, subject: str = "", **values: object) -> Problem:
        """The formatted problem; a KeyError when a template needs a value that was not given (caught by tests)."""
        spec = self._specs[code]
        return Problem(code, subject, spec.cause.format(**values), spec.fix.format(**values))


COMMON = Catalog(
    "common",
    ProblemSpec(
        "name_case_clash",
        "{name} differs only in letter case from {existing}, which exists; names ignore letter case so that Windows "
        "never overwrites one with the other.",
        "Use {suggestion}.",
    ),
    ProblemSpec(
        "name_kind_clash",
        "{name} is taken: {existing} exists as a {existing_kind} at the same place, and a folder and a file cannot "
        "share a name (Windows and macOS refuse it on pull).",
        "{remedy}",
    ),
    ProblemSpec("invalid_name", "{name} is not a plain file name: {reason}.", "{remedy}"),
    # One code for "the same name twice" in one call: a push (paths), a build or a run (file names).
    ProblemSpec("listed_twice", "{name} is listed twice in the same {call}.", "List each {item} once."),
)

VALIDATION_FIX = "Send a value that matches the schema at /api/openapi.json."


def validation_problems(errors: list[dict[str, object]], prefix: str = "") -> list[Problem]:
    """Pydantic errors as problems (`invalid_field`, at most 20): request bodies, upload fields, MCP arguments."""
    found = []
    for error in errors[:20]:
        loc = error.get("loc", ())
        where = ".".join(str(part) for part in loc) if isinstance(loc, (list, tuple)) else str(loc)
        subject = f"{prefix}{where}" if where else prefix.rstrip(".")
        found.append(Problem("invalid_field", subject, str(error.get("msg", "not valid")) + ".", VALIDATION_FIX, True))
    return found


# The remedies of `name_kind_clash`, by what the caller tried to create.
FILE_WHERE_FOLDER = "Put the file inside {existing}/ or give it another name."
FOLDER_WHERE_FILE = "Give the folder another name; {existing} stays a file."
