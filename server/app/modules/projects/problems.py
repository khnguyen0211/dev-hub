"""Problem catalog of the projects module: projects, access and the folder structure (ADR 0014, plan 005 D2.2)."""

from app.shared.problems import Catalog, ProblemSpec

PROJECTS = Catalog(
    "projects",
    ProblemSpec(
        "project_not_visible",
        "No project named {name!r} is visible to {user}: it does not exist or you have no role in it.",
        "Use a project name that list_projects shows, or ask a project owner to invite you.",
    ),
    ProblemSpec(
        "needs_owner",
        "{user} is {role} of {project}, and {action} needs a project owner.",
        "Ask a project owner of {project} to do it (web: Projects → Users lists them).",
    ),
    ProblemSpec(
        "folder_creation_not_allowed",
        'Only project owners add folders in {project}: "Pushes create folders" is off and you are a member.',
        "Use an existing folder (get_project lists them), or ask a project owner to add {folder}/ or to turn on "
        '"Pushes create folders".',
    ),
    ProblemSpec(
        "too_many_new_folders",
        "This {action} would create {count} folders; one push or one folder creation makes at most {limit}.",
        "Send it in parts of at most {limit} new folders, or create the structure first with devhub init.",
    ),
    ProblemSpec(
        "folder_exists",
        "Folder {folder}/ exists already.",
        "Use it as it is, or change its description and types with PATCH …/folders/{folder_id}.",
    ),
    ProblemSpec(
        "folder_not_found",
        "There is no folder with this id in {project}.",
        "List the folders (get_project, or GET …/folders) and use one of their ids.",
    ),
)
