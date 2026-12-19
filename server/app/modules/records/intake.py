"""Intake of the files of a build or a run: store each blob, then classify and measure it (plan 005 D5.3)."""

import mimetypes
from typing import TYPE_CHECKING, BinaryIO
from uuid import UUID

from app.infra.text_files import scan_text_file
from app.modules.records.domain import RecordPolicy
from app.modules.records.schemas import StagedFile

if TYPE_CHECKING:
    from app.services import AppContext


class RecordIntake:
    def __init__(self, ctx: "AppContext") -> None:
        self.ctx = ctx

    async def stage(
        self, workspace_id: UUID, uploads: list[tuple[str, BinaryIO]], policy: RecordPolicy
    ) -> list[StagedFile]:
        """Stores every file and measures it. Call with no transaction open: storing may take minutes (plan 002).
        Blobs are content-addressed, so a blob left by a later failure is harmless."""
        staged = []
        for name, source in uploads:
            blob = await self.ctx.storage.store(workspace_id, source, policy.max_file_bytes)
            scan = await scan_text_file(await self.ctx.storage.local_path(workspace_id, blob.sha256))
            fallback = "text/plain" if scan.is_text else "application/octet-stream"
            staged.append(
                StagedFile(
                    name=name,
                    sha256=blob.sha256,
                    size=blob.size,
                    content_type=mimetypes.guess_type(name)[0] or fallback,
                    kind=scan.kind,
                    line_count=scan.line_count,
                    error_count=scan.error_count if policy.count_errors else 0,
                )
            )
        return staged
