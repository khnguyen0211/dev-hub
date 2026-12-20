"""Problem catalog of the files module: why a push or a read is refused (ADR 0014, plan 005 D2.2)."""

from app.shared.problems import Catalog, ProblemSpec

FILES = Catalog(
    "files",
    ProblemSpec(
        "type_not_allowed",
        "Folder {folder}/ takes only {allowed}; {path} is {ext}.",
        "Put the file in a folder that takes {ext} (get_project lists each folder's types), or ask a project owner "
        "to allow {ext} in {folder}/.",
    ),
    ProblemSpec(
        "invalid_path",
        "{path!r} is not a valid project path: it {reason}.",
        "Use a relative path with '/' between folders and no '.', '..' or special characters, such as Logs/a.md.",
    ),
    ProblemSpec(
        "invalid_sha256",
        "The sha256 given for {path} is not 64 lowercase hex characters.",
        "Send the SHA-256 of the file's bytes as 64 lowercase hex characters.",
    ),
    ProblemSpec(
        "too_large",
        "{path} has {size} bytes, over the limit of {limit} bytes for a project file.",
        "Keep project files under the limit: split the file, or publish large binaries as a build.",
    ),
    ProblemSpec(
        "stale_base",
        "{path}: {reason}.",
        "{remedy}",
    ),
    ProblemSpec(
        "missing_part",
        "No content was sent for {path} (multipart part {part}).",
        "Send each listed file as its part file0, file1, … in the order of the manifest.",
    ),
    ProblemSpec(
        "sha_mismatch",
        "The content sent for {path} does not match its sha256 in the manifest.",
        "Compute the sha256 of the exact bytes you send, then push again.",
    ),
    ProblemSpec(
        "not_in_newest",
        "{paths} {verb} not in the newest revision.",
        "Delete only paths that list_files shows at the newest revision.",
    ),
    ProblemSpec(
        "move_to_itself",
        "{path} is moved to the path it already has.",
        "Give a different to_path, or leave this file out of the move.",
    ),
)

# The reasons and remedies of `stale_base`, by the state of the file on the server.
STALE_GONE = ("based on version {base}, but the file no longer exists", "Pull, then push it as a new file (no base).")
STALE_EXISTS = (
    "the file already exists at version {expected}",
    "Pull it, merge, and push with base_version {expected}.",
)
STALE_NEWER = ("based on version {base}, but version {expected} is newer", "Pull it, merge, and push again.")
