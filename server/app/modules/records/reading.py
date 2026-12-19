"""Reading slices of the text files of builds and runs (plan 005 D5.3): archives and binaries are refused with the
command that downloads them."""

from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING
from uuid import UUID

from app.infra.text_files import read_line_slice, scan_text_file
from app.modules.records.domain import RecordPolicy, not_readable
from app.modules.records.schemas import LogLine, RecordFileRef, TextSlice
from app.shared.content_kind import ContentKind

if TYPE_CHECKING:
    from app.services import AppContext

MAX_SLICE = 400
# Called with (kind, line_count) when the reader measured a file whose row had no line count, so the caller keeps it.
Remember = Callable[[str, int | None], Awaitable[None]]


class RecordReader:
    def __init__(self, ctx: "AppContext") -> None:
        self.ctx = ctx

    async def lines(
        self,
        workspace_id: UUID,
        file: RecordFileRef,
        policy: RecordPolicy,
        key: str,
        from_line: int,
        limit: int,
        grep: str | None,
        remember: Remember | None = None,
    ) -> TextSlice:
        """Up to `limit` (at most 400) lines from `from_line`; with grep, only lines that contain it. `key` is the
        record's version or number, for the pull command of a refusal.

        An archive or a binary file is refused from its stored kind, without touching its blob. A text file recorded
        before plan 005 has no line count and a kind the migration guessed from its name (D10.10): it is measured
        once, and `remember` keeps the measure, so the next read neither scans it again nor trusts the guess."""
        if file.kind != ContentKind.TEXT:
            raise not_readable(file.name, file.kind, policy, key)
        total = file.line_count
        if total is None:
            scan = await scan_text_file(await self.ctx.storage.local_path(workspace_id, file.sha256))
            if remember is not None:
                await remember(scan.kind.value, scan.line_count)
            if scan.line_count is None:
                raise not_readable(file.name, scan.kind.value, policy, key)
            total = scan.line_count
        path = await self.ctx.storage.local_path(workspace_id, file.sha256)
        size = max(1, min(limit, MAX_SLICE))
        picked = await read_line_slice(path, from_line, size, grep or None)
        last = picked[-1][0] if picked else total
        more = last < total and len(picked) >= size
        return TextSlice(
            total_lines=total,
            from_line=max(from_line, 1),
            lines=[LogLine(n=n, text=t) for n, t in picked],
            next_from_line=last + 1 if more else None,
        )
