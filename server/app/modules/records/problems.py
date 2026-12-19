"""Problem catalog of the records module: why the files of a build or a run are refused or not readable (ADR 0014,
plan 005 D2.2). `folder_given` is the CLI's own (it sees folders; the server receives names only)."""

from app.shared.problems import Catalog, ProblemSpec

RECORDS = Catalog(
    "records",
    ProblemSpec(
        "no_files",
        "A {record} needs at least one file.",
        "Pass the files of the {record}.",
    ),
    ProblemSpec(
        "too_many_files",
        "A {record} takes at most {limit} files; {count} were given.",
        "Pass at most {limit} files: split them over two {record}s, or zip some of them (an archive is stored as "
        "is and is not readable on dev-hub).",
    ),
    ProblemSpec(
        "not_readable",
        "{name} is {article} {kind} file; dev-hub reads text files only and never opens archives.",
        "Download it with `{pull_command}` and open it on your computer.",
    ),
)
