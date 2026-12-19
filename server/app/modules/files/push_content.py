"""The content of a push: each staged part checked against its manifest entry and turned into what a file version
stores, with its kind and, for text up to `text_max_bytes`, its text in the encoding the bytes show (plan 005 D5.4).
"""

import mimetypes
from typing import TYPE_CHECKING
from uuid import UUID

from app.modules.files.domain import PushPlan
from app.modules.files.problems import FILES
from app.modules.files.repository import StoredContent
from app.modules.files.schemas import PushManifest
from app.shared.content_kind import SNIFF_BYTES, decode, sniff
from app.shared.errors import PushRefused
from app.shared.ports import StoredBlob
from app.shared.text import count_lines

if TYPE_CHECKING:
    from app.services import AppContext


async def stored_contents(
    ctx: "AppContext", workspace_id: UUID, manifest: PushManifest, plan: PushPlan, staged: dict[int, StoredBlob]
) -> dict[str, StoredContent]:
    """path → content for every changed file of the plan; PushRefused when a part is missing or differs."""
    index_of = {f.path: i for i, f in enumerate(manifest.files)}
    wanted = {f.path: f for f in manifest.files}
    stored: dict[str, StoredContent] = {}
    for planned in plan.changed:
        blob = staged.get(index_of[planned.path])
        if blob is None:
            part = f"file{index_of[planned.path]}"
            raise PushRefused.of(FILES.problem("missing_part", planned.path, path=planned.path, part=part))
        if blob.sha256 != wanted[planned.path].sha256.lower():
            raise PushRefused.of(FILES.problem("sha_mismatch", planned.path, path=planned.path))
        # The kind from the first bytes; the text (for search and read_file) only up to text_max_bytes.
        readable = blob.size <= ctx.settings.text_max_bytes
        size = blob.size if readable else min(blob.size, SNIFF_BYTES)
        data = await ctx.storage.read_head(workspace_id, blob.sha256, size)
        found = sniff(data)
        text = decode(data, found.encoding) if readable and found.encoding is not None else None
        stored[planned.path] = StoredContent(
            sha256=blob.sha256,
            size=blob.size,
            content_type=mimetypes.guess_type(planned.path)[0]
            or ("text/plain" if found.is_text else "application/octet-stream"),
            text_content=text,
            kind=found.kind,
            line_count=count_lines(text) if text is not None else None,
        )
    return stored
