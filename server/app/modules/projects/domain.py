"""Project rules without I/O: roles and permissions (the one policy), names, folder paths and extensions."""

import re
from enum import StrEnum

from app.shared.errors import InvalidInput

PROJECT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
MACHINE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
SEGMENT = re.compile(r"^[^\x00-\x1f/\\:*?\"<>|]+$")
EXTENSION = re.compile(r"^\.[a-z0-9][a-z0-9._-]{0,15}$")
MAX_PATH = 400


class Role(StrEnum):
    OWNER = "owner"
    MEMBER = "member"


class Permission(StrEnum):
    READ = "read"
    WRITE_FILES = "write_files"
    PUBLISH_BUILD = "publish_build"
    PUSH_RUN = "push_run"
    MANAGE_STRUCTURE = "manage_structure"
    DELETE_FILES = "delete_files"
    MANAGE_MEMBERS = "manage_members"
    PIN_BUILD = "pin_build"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.OWNER: frozenset(Permission),
    Role.MEMBER: frozenset({Permission.READ, Permission.WRITE_FILES, Permission.PUBLISH_BUILD, Permission.PUSH_RUN}),
}


def allows(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[role]


def validate_project_name(name: str) -> str:
    if not PROJECT_NAME.match(name):
        raise InvalidInput("A project name uses 2–63 lowercase letters, digits and dashes, e.g. sample-project.")
    return name


def validate_machine_name(name: str) -> str:
    if not MACHINE_NAME.match(name):
        raise InvalidInput("A machine name uses lowercase letters, digits and dashes, e.g. test-pc.")
    return name


def path_problem(path: str) -> str | None:
    """Why a relative path (file or folder) is not acceptable, or None. '' (the root) is acceptable."""
    if path == "":
        return None
    if len(path) > MAX_PATH:
        return f"longer than {MAX_PATH} characters"
    if path.startswith("/") or path.endswith("/") or "\\" in path:
        return "must be relative, use '/' and have no leading or trailing slash"
    for segment in path.split("/"):
        if segment in ("", ".", ".."):
            return "contains an empty, '.' or '..' segment"
        if not SEGMENT.match(segment) or segment != segment.strip():
            return f"segment {segment!r} has a forbidden character or surrounding spaces"
    return None


def normalize_folder_path(path: str) -> str:
    cleaned = path.strip().strip("/")
    problem = path_problem(cleaned)
    if problem:
        raise InvalidInput(f"Folder path {path!r} {problem}.")
    return cleaned


def parent_of(path: str) -> str:
    return path.rsplit("/", 1)[0] if "/" in path else ""


def ancestors(path: str) -> list[str]:
    """Ancestor folder paths of a folder path, nearest first, ending with the root ''."""
    found: list[str] = []
    while path:
        path = parent_of(path)
        found.append(path)
    return found


def extension_of(path: str) -> str:
    name = path.rsplit("/", 1)[-1]
    return "." + name.rsplit(".", 1)[-1].lower() if "." in name.lstrip(".") else ""


def normalize_extensions(values: list[str]) -> list[str]:
    result: list[str] = []
    for value in values:
        ext = value.strip().lower()
        ext = ext if ext.startswith(".") else "." + ext
        if not EXTENSION.match(ext):
            raise InvalidInput(f"File type {value!r} is not an extension such as .md or .log.")
        if ext not in result:
            result.append(ext)
    return result


def extension_allowed(path: str, allowed: list[str]) -> bool:
    return not allowed or extension_of(path) in allowed


def member_may_create_folder(path: str, open_folders: set[str]) -> bool:
    """A member creates a folder only below an open folder (ADR 0005)."""
    return any(ancestor in open_folders for ancestor in ancestors(path))
