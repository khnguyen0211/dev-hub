"""Project routes: projects, members, structure (folders), overview and activity."""

from uuid import UUID

from fastapi import APIRouter, Query

from app.api.deps import ActorDep, ServicesDep
from app.modules.overview.schemas import ActivityPage, OverviewOut, ProjectSummary
from app.modules.projects.schemas import (
    FolderIn,
    FolderOut,
    FolderPatch,
    MemberIn,
    MemberOut,
    ProjectIn,
    ProjectOut,
    StructureIn,
)

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.get("", response_model=list[ProjectSummary])
async def list_projects(actor: ActorDep, services: ServicesDep) -> list[ProjectSummary]:
    return await services.overview.project_summaries(actor)


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(data: ProjectIn, actor: ActorDep, services: ServicesDep) -> ProjectOut:
    return await services.projects.create(actor, data.name, data.description)


@router.get("/{project}", response_model=ProjectOut)
async def get_project(project: str, actor: ActorDep, services: ServicesDep) -> ProjectOut:
    return await services.projects.get(actor, project)


@router.get("/{project}/overview", response_model=OverviewOut)
async def overview(project: str, actor: ActorDep, services: ServicesDep) -> OverviewOut:
    return await services.overview.overview(actor, project)


@router.get("/{project}/activity", response_model=ActivityPage)
async def activity(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    machine: str | None = None,
    kind: str | None = None,
    refused: bool = False,
    cursor: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=200),
) -> ActivityPage:
    return await services.overview.activity_page(actor, project, machine, kind, refused, cursor, limit)


@router.get("/{project}/members", response_model=list[MemberOut])
async def members(project: str, actor: ActorDep, services: ServicesDep) -> list[MemberOut]:
    return await services.projects.members(actor, project)


@router.put("/{project}/members/{machine_id}", response_model=list[MemberOut])
async def set_member(
    project: str, machine_id: UUID, data: MemberIn, actor: ActorDep, services: ServicesDep
) -> list[MemberOut]:
    return await services.projects.set_member(actor, project, machine_id, data.role)


@router.delete("/{project}", status_code=204)
async def delete_project(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    confirm: str = Query(description="The project name typed again; the delete is refused otherwise."),
) -> None:
    """Deletes the project with its folders, files, builds, runs and activity. Owner only, not undoable."""
    await services.projects.delete_project(actor, project, confirm)


@router.delete("/{project}/members/{machine_id}", response_model=list[MemberOut])
async def remove_member(project: str, machine_id: UUID, actor: ActorDep, services: ServicesDep) -> list[MemberOut]:
    return await services.projects.remove_member(actor, project, machine_id)


@router.get("/{project}/folders", response_model=list[FolderOut])
async def folders(project: str, actor: ActorDep, services: ServicesDep) -> list[FolderOut]:
    return await services.projects.folders(actor, project)


@router.post("/{project}/folders", response_model=FolderOut, status_code=201)
async def create_folder(project: str, data: FolderIn, actor: ActorDep, services: ServicesDep) -> FolderOut:
    return await services.projects.create_folder(actor, project, data)


@router.post("/{project}/folders:init", response_model=list[FolderOut], status_code=201)
async def init_structure(project: str, data: StructureIn, actor: ActorDep, services: ServicesDep) -> list[FolderOut]:
    return await services.projects.init_structure(actor, project, data)


@router.patch("/{project}/folders/{folder_id}", response_model=FolderOut)
async def update_folder(
    project: str, folder_id: UUID, data: FolderPatch, actor: ActorDep, services: ServicesDep
) -> FolderOut:
    return await services.projects.update_folder(actor, project, folder_id, data)


@router.delete("/{project}/folders/{folder_id}", status_code=204)
async def delete_folder(project: str, folder_id: UUID, actor: ActorDep, services: ServicesDep) -> None:
    await services.projects.delete_folder(actor, project, folder_id)
