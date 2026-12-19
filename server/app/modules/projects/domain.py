"""Project rules without I/O: roles and permissions (the one policy), names, folder paths and extensions."""

import re
from enum import StrEnum
from uuid import UUID

from app.shared.errors import InvalidInput

PROJECT_NAME = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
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
    MANAGE_USERS = "manage_users"
    PIN_BUILD = "pin_build"
    DELETE_PROJECT = "delete_project"


ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.OWNER: frozenset(Permission),
    Role.MEMBER: frozenset({Permission.READ, Permission.WRITE_FILES, Permission.PUBLISH_BUILD, Permission.PUSH_RUN}),
}


# Done only in a web session, whatever the role (requirements FR-10): never offered to a device.
WEB_ONLY = frozenset({Permission.MANAGE_USERS, Permission.DELETE_PROJECT})


def allows(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS[role]


def permissions_for(role: Role, via_device: bool) -> list[str]:
    """What the caller may do in the project, for the API answer (the web shows only these actions)."""
    granted = ROLE_PERMISSIONS[role] - (WEB_ONLY if via_device else frozenset())
    return sorted(p.value for p in granted)


def leaves_no_owner(roles: dict[UUID, str], user_id: UUID, new_role: str | None) -> bool:
    """Whether giving `user_id` the role `new_role` (None: no role) takes the project's last owner away."""
    if roles.get(user_id) != Role.OWNER or new_role == Role.OWNER:
        return False
    return not any(role == Role.OWNER for other, role in roles.items() if other != user_id)


def validate_project_name(name: str) -> str:
    if not PROJECT_NAME.match(name):
        raise InvalidInput(
            f"{name!r} is not a project name: it uses 2–63 lowercase letters, digits and dashes.",
            fix="Use a name such as sample-project.",
        )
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
        raise InvalidInput(
            f"Folder path {path!r} {problem}.",
            fix="Use a relative path with '/' between folders, such as Logs/FITS-782.",
        )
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
            raise InvalidInput(f"File type {value!r} is not an extension.", fix="Give extensions such as .md or .log.")
        if ext not in result:
            result.append(ext)
    return result


def extension_allowed(path: str, allowed: list[str]) -> bool:
    return not allowed or extension_of(path) in allowed


def member_may_create_folder(path: str, open_folders: set[str]) -> bool:
    """A member creates a folder only below an open folder (ADR 0005)."""
    return any(ancestor in open_folders for ancestor in ancestors(path))
