"""The connect page: the signed-in user names the device and allows or denies a client (D5.3, D5.4).

Web session only: a device token, even a stolen one, can never approve another grant (D6).
"""

from typing import TYPE_CHECKING
from urllib.parse import urlsplit

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.activity.service import ActivityService
from app.modules.devices.domain import device_hint
from app.modules.devices.service import DevicesService
from app.modules.devices.tokens import TokensService
from app.modules.oauth import domain
from app.modules.oauth.models import OAuthClient, OAuthRequest
from app.modules.oauth.repository import OAuthRepository
from app.modules.oauth.schemas import ConnectProject, ConnectRedirectOut, ConnectViewOut
from app.modules.projects.service import ProjectsService
from app.shared.actor import UserActor, require_web_session
from app.shared.errors import NotFound

if TYPE_CHECKING:
    from app.services import AppContext


class ConnectService:
    def __init__(
        self,
        session: AsyncSession,
        ctx: "AppContext",
        devices: DevicesService,
        tokens: TokensService,
        projects: ProjectsService,
        activity: ActivityService,
    ) -> None:
        self.session = session
        self.ctx = ctx
        self.devices = devices
        self.tokens = tokens
        self.projects = projects
        self.activity = activity
        self.repo = OAuthRepository(session)

    async def view(self, actor: UserActor, request_id: str) -> ConnectViewOut:
        require_web_session(actor, "Connecting a device")
        request, client = await self._open(request_id)
        devices = await self.devices.names_of(actor.user_id)
        return ConnectViewOut(
            client_name=client.client_name,
            redirect_host=urlsplit(request.redirect_uri).netloc,
            devices=devices,
            suggested_device=device_hint(client.client_name) or (devices[0] if devices else None),
            projects=[ConnectProject(name=p.name, role=p.role) for p in await self.projects.list_visible(actor)],
            expires_at=request.expires_at,
        )

    async def allow(self, actor: UserActor, request_id: str, device_name: str) -> ConnectRedirectOut:
        """Device, grant, code and decision in one commit; the code goes to the client's own redirect URI."""
        require_web_session(actor, "Connecting a device")
        request, client = await self._open(request_id, lock=True)
        now, code = self.ctx.clock.now(), domain.new_code()
        device = await self.devices.ensure_device(actor.user_id, device_name)
        grant_id = await self.tokens.grant_for(device.id, client.client_id, client.client_name)
        self.repo.add_code(code.hash, grant_id, request, now + domain.CODE_TTL)
        self.repo.decide(request, now)
        await self.repo.mark_clients_used([client.client_id], now)
        self.activity.record(actor, None, "connect_device", "device", f"{client.client_name} on {device.name}")
        await self.session.commit()
        return ConnectRedirectOut(
            redirect_to=domain.with_query(request.redirect_uri, code=code.plain, state=request.state)
        )

    async def deny(self, actor: UserActor, request_id: str) -> ConnectRedirectOut:
        require_web_session(actor, "Denying a device")
        request, _ = await self._open(request_id, lock=True)
        self.repo.decide(request, self.ctx.clock.now())
        await self.session.commit()
        return ConnectRedirectOut(
            redirect_to=domain.with_query(request.redirect_uri, error="access_denied", state=request.state)
        )

    async def _open(self, request_id: str, *, lock: bool = False) -> tuple[OAuthRequest, OAuthClient]:
        id_hash = domain.request_id_hash(request_id)
        request = await self.repo.open_request(id_hash, self.ctx.clock.now(), lock=lock) if id_hash else None
        client = await self.repo.client(request.client_id) if request else None
        if request is None or client is None:
            raise NotFound(
                "This link cannot connect anything: it expired or was used.",
                fix="Start the sign-in again from the program (devhub login, or /mcp in Claude Code).",
                details={"reason": "connect_request_invalid"},
            )
        return request, client
