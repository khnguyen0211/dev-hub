"""The users of a project and their roles (plan 003 D4.1). Changes need a web session."""

from uuid import UUID

from fastapi import APIRouter

from app.api.deps import ActorDep, ServicesDep, WebSessionDep
from app.modules.projects.schemas import ProjectUserOut, ProjectUserRoleIn

router = APIRouter(prefix="/api/v1/projects", tags=["project users"])


@router.get("/{project}/users", response_model=list[ProjectUserOut])
async def list_project_users(project: str, actor: ActorDep, services: ServicesDep) -> list[ProjectUserOut]:
    return await services.project_users.list_users(actor, project)


@router.put("/{project}/users/{user_id}", response_model=list[ProjectUserOut])
async def set_user_role(
    project: str, user_id: UUID, data: ProjectUserRoleIn, actor: WebSessionDep, services: ServicesDep
) -> list[ProjectUserOut]:
    return await services.project_users.set_role(actor, project, user_id, data.role)


@router.delete("/{project}/users/{user_id}", response_model=list[ProjectUserOut])
async def remove_user(project: str, user_id: UUID, actor: WebSessionDep, services: ServicesDep) -> list[ProjectUserOut]:
    return await services.project_users.remove(actor, project, user_id)


@router.post("/{project}/leave", status_code=204)
async def leave_project(project: str, actor: WebSessionDep, services: ServicesDep) -> None:
    await services.project_users.leave(actor, project)
