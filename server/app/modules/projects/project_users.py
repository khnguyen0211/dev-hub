"""The users of a project and their roles (ADR 0011): list, change, remove, leave, add. Web session only, but the list.

A project always keeps an owner: changes are serialized by the project lock and refused as `last_owner` (D5.7).
"""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.devices.service import DevicesService
from app.modules.projects import domain
from app.modules.projects.domain import Permission
from app.modules.projects.repository import ProjectsRepository
from app.modules.projects.schemas import ProjectRef, ProjectUserOut
from app.modules.projects.service import ProjectsService
from app.modules.users.service import UsersService
from app.shared.actor import Actor, require_web_session
from app.shared.errors import Conflict, NotFound


class ProjectUsersService:
    def __init__(
        self,
        session: AsyncSession,
        projects: ProjectsService,
        users: UsersService,
        devices: DevicesService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.projects = projects
        self.users = users
        self.devices = devices
        self.activity = activity
        self.repo = ProjectsRepository(session)

    async def list_users(self, actor: Actor, project: str) -> list[ProjectUserOut]:
        ref = await self.projects.require(actor, project)
        roles = await self.repo.roles(ref.id)
        users = await self.users.users_by_ids(list(roles))
        active = await self.activity.member_activity(ref.id)
        devices = await self.devices.devices_by_ids([d for a in active.values() for d in a.device_ids])
        found = [
            ProjectUserOut(
                user_id=user.id,
                name=user.name,
                email=user.email,
                role=roles[user.id],
                devices=[devices[d].name for d in active[user.id].device_ids if d in devices]
                if user.id in active
                else [],
                last_active_at=active[user.id].last_active_at if user.id in active else None,
                is_you=user.id == actor.user_id,
            )
            for user in users.values()
        ]
        return sorted(found, key=lambda u: (u.role != "owner", u.name.lower(), u.email))

    async def set_role(self, actor: Actor, project: str, user_id: UUID, role: str) -> list[ProjectUserOut]:
        ref, roles = await self._locked(actor, project, Permission.MANAGE_USERS, "Changing a role")
        name = await self._name_of(roles, user_id)
        self._keep_an_owner(roles, user_id, role)
        if roles[user_id] != role:
            await self.repo.set_role(ref.id, user_id, role)
            self.activity.record(actor, ref.id, "set_role", "users", f"{name} is {role}")
        await self.session.commit()
        return await self.list_users(actor, project)

    async def remove(self, actor: Actor, project: str, user_id: UUID) -> list[ProjectUserOut]:
        """Takes another user's role away; one's own role goes with `leave`."""
        ref, roles = await self._locked(actor, project, Permission.MANAGE_USERS, "Removing a user")
        name = await self._name_of(roles, user_id)
        self._keep_an_owner(roles, user_id, None)
        if user_id == actor.user_id:
            raise Conflict(
                "You cannot remove yourself from the project here.",
                fix="Use Leave to give up your own role.",
                details={"reason": "use_leave"},
            )
        await self.repo.remove_user(ref.id, user_id)
        self.activity.record(actor, ref.id, "remove_user", "users", f"removed {name}")
        await self.session.commit()
        return await self.list_users(actor, project)

    async def leave(self, actor: Actor, project: str) -> None:
        ref, roles = await self._locked(actor, project, Permission.READ, "Leaving a project")
        self._keep_an_owner(roles, actor.user_id, None)
        await self.repo.remove_user(ref.id, actor.user_id)
        self.activity.record(actor, ref.id, "leave_project", "users", f"{actor.name} left")
        await self.session.commit()

    async def add(self, project_id: UUID, user_id: UUID, role: str) -> bool:
        """In the caller's transaction: gives the user a role; False when they have one already (it stays)."""
        return await self.repo.insert_user(project_id, user_id, role)

    async def has_role(self, project_id: UUID, user_id: UUID) -> bool:
        return await self.repo.role_of(project_id, user_id) is not None

    async def counts(self, project_ids: list[UUID]) -> dict[UUID, int]:
        """Users per project (the invitation shows it before its e-mail's user has a role)."""
        return await self.repo.user_counts(project_ids)

    async def _locked(
        self, actor: Actor, project: str, permission: Permission, action: str
    ) -> tuple[ProjectRef, dict[UUID, str]]:
        """Authorizes, locks the project, and authorizes again: the role may have changed while waiting."""
        require_web_session(actor, action)
        ref = await self.projects.require(actor, project, permission)
        await self.projects.lock(ref.id)
        ref = await self.projects.require(actor, project, permission)
        return ref, await self.repo.roles(ref.id)

    async def _name_of(self, roles: dict[UUID, str], user_id: UUID) -> str:
        user = await self.users.user(user_id) if user_id in roles else None
        if user is None:
            raise NotFound("This user has no role in the project.", fix="Reload the users of the project.")
        return user.name

    @staticmethod
    def _keep_an_owner(roles: dict[UUID, str], user_id: UUID, new_role: str | None) -> None:
        if domain.leaves_no_owner(roles, user_id, new_role):
            raise Conflict(
                "A project keeps at least one owner, and this change would leave none.",
                fix="Make another user owner first.",
                details={"reason": "last_owner"},
            )
