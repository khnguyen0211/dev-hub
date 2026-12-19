"""Safe downloads: attachment unless a known image type, nosniff, never rendered as HTML by the browser."""

from fastapi.responses import FileResponse

from app.shared.errors import NotFound
from app.shared.ports import RawFile

INLINE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}


def file_response(raw: RawFile) -> FileResponse:
    if not raw.path.is_file():
        raise NotFound(
            "The stored content of this file is missing on the server.",
            fix="Tell the admin of this dev-hub; the file has to be pushed again.",
        )
    inline = raw.content_type in INLINE_TYPES
    return FileResponse(
        raw.path,
        filename=raw.filename,
        media_type=raw.content_type if inline else "application/octet-stream",
        content_disposition_type="inline" if inline else "attachment",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )
