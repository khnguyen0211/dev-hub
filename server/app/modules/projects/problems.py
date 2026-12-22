"""Problem catalog of the projects module: projects, access and the folder structure (ADR 0014, plan 005 D2.2).

`outside_structure` lives here, not with the files: the folder rules of `structure.py` decide it for a push."""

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
        "outside_structure",
        "Folder {folder}/ does not exist and this project does not let a push create folders "
        "(push_creates_folders is false).",
        "Put the file in an existing folder listed by get_project, or ask a project owner to add {folder}/ "
        '(web: Projects → Structure; CLI: devhub mkdir {folder}) or to turn on "Pushes create folders".',
    ),
    ProblemSpec(
        "folder_creation_not_allowed",
        'Only project owners add folders in {project}: "Pushes create folders" is off and you are a member.',
        "Use an existing folder (get_project lists them), or ask a project owner to add {folder}/ or to turn on "
        '"Pushes create folders".',
    ),
    ProblemSpec(  # ADR 0026: agents follow folder descriptions
        "description_needs_owner",
        "Only an owner of {project} writes folder descriptions; {folder}/ was not created.",
        "Create it without a description, and ask an owner to describe it.",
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
        "structure_exists",
        "{project} already has a structure; a whole structure is set at once only in a project without folders.",
        "Add folders one by one (devhub mkdir, or the web), or push files into new folders.",
    ),
    ProblemSpec(
        "folder_not_found",
        "There is no folder with this id in {project}.",
        "List the folders (get_project, or GET …/folders) and use one of their ids.",
    ),
)
