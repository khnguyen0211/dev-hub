"""Device use cases: a user's own computers, listed and revoked, named by the connect page (D2.1, D5.6)."""

import logging
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.devices import domain
from app.modules.devices.models import Device
from app.modules.devices.repository import DevicesRepository
from app.modules.devices.schemas import DeviceOut, DeviceRef
from app.shared.actor import UserActor, require_web_session
from app.shared.errors import Conflict, NotFound

if TYPE_CHECKING:
    from app.services import AppContext

log = logging.getLogger("devhub.devices")
ProjectNames = Callable[[UUID, list[UUID]], Awaitable[dict[UUID, str]]]


def _ref(device: Device) -> DeviceRef:
    return DeviceRef(device.id, device.user_id, device.name)


class DevicesService:
    def __init__(
        self, session: AsyncSession, ctx: "AppContext", activity: ActivityService, project_names: ProjectNames
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.activity = activity
        self.project_names = project_names  # (user, project ids) → names the user can open (services.py, I7)
        self.repo = DevicesRepository(session)

    async def list_mine(self, actor: UserActor) -> list[DeviceOut]:
        devices = await self.repo.live_devices(actor.user_id)
        return await self._out(actor, devices)

    async def revoke(self, actor: UserActor, device_id: UUID) -> DeviceOut:
        """Ends every token of the device at once; what it pushed stays, credited to the user and its name."""
        require_web_session(actor, "Revoking a device")
        device = await self.repo.lock_live_device(actor.user_id, device_id)
        if device is None:
            raise NotFound(
                "You have no connected device with this id.", fix="List your devices (My devices) and use one of them."
            )
        (out,) = await self._out(actor, [device])
        await self.repo.revoke_device(device, self.ctx.clock.now())
        self.activity.record(actor, None, "revoke_device", "device", f"revoked {device.name}")
        await self.session.commit()
        return out.model_copy(update={"expires_at": None})

    async def names_of(self, user_id: UUID) -> list[str]:
        """The user's live devices for the connect page, most recently used first."""
        return [d.name for d in await self.repo.live_devices(user_id)]

    async def ensure_device(self, user_id: UUID, name: str) -> DeviceRef:
        """In the caller's transaction: the user's live device with this name, made when there is none.

        Two requests with the same name share one device: the loser of the race reads the winner's (D7)."""
        name = domain.validate_device_name(name)
        device = (
            await self.repo.live_device(user_id, name)
            or await self.repo.insert_device(user_id, name)
            or await self.repo.live_device(user_id, name)
        )
        if device is None:  # the winner was revoked in between
            raise Conflict(f"Device {name} was revoked while it was being connected.", fix="Connect the device again.")
        return _ref(device)

    async def devices_by_ids(self, ids: list[UUID]) -> dict[UUID, DeviceRef]:
        return {d.id: _ref(d) for d in await self.repo.devices_by_ids(ids)}

    async def touch(self, device_id: UUID, grant_id: UUID) -> None:
        """Records the use in its own short transaction: a side effect never fails the call it belongs to."""
        try:
            async with self.ctx.db.sessions() as side:
                await DevicesRepository(side).touch(device_id, grant_id, self.ctx.clock.now())
                await side.commit()
        except Exception:
            log.exception("could not record the use of a device")

    async def _out(self, actor: UserActor, devices: list[Device]) -> list[DeviceOut]:
        ids = [d.id for d in devices]
        grants = await self.repo.live_grants(ids, self.ctx.clock.now())
        last = await self.activity.last_project_of_devices(ids)
        names = await self.project_names(actor.user_id, list(set(last.values())))
        result = []
        for device in devices:
            mine = [(name, expiry) for owner, name, expiry in grants if owner == device.id]
            project_id = last.get(device.id)
            result.append(
                DeviceOut(
                    id=device.id,
                    name=device.name,
                    clients=sorted({name for name, _ in mine}),
                    created_at=device.created_at,
                    last_used_at=device.last_used_at,
                    last_project=names.get(project_id) if project_id else None,
                    expires_at=max((e for _, e in mine if e is not None), default=None),
                    is_current=device.id == actor.device_id,
                )
            )
        return result
