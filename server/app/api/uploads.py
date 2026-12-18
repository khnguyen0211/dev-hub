"""Multipart parsing for pushes, builds and runs: one JSON field plus file parts named file0, file1, …

Limits are enforced while the body streams in, before anything reaches the blob store (tech design D6):
each file part is cut off at the per-file limit of its kind and the whole body at `max_request_bytes`, so a
caller cannot fill the server's disk with temporary files. Parts are spooled to temporary files (a 2 GB build
never sits in memory). Routes authorize the caller before calling `parse_multipart`.
"""

from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING, Any, BinaryIO

from fastapi import Request
from pydantic import BaseModel, ValidationError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser

from app.modules.projects.domain import Permission
from app.shared.actor import Actor
from app.shared.errors import InvalidInput, StorageFailed, TooLarge

if TYPE_CHECKING:
    from app.services import Services

MAX_PARTS = 2001
MAX_FIELD_BYTES = 4 * 1024 * 1024


class _LimitedParser(MultiPartParser):
    """Starlette's parser with a running byte count per file part (Starlette only limits non-file fields)."""

    def __init__(self, request: Request, stream: AsyncGenerator[bytes], file_limit: int) -> None:
        super().__init__(request.headers, stream, max_files=MAX_PARTS, max_fields=10, max_part_size=MAX_FIELD_BYTES)
        self._file_limit = file_limit
        self._part_bytes = 0

    def on_part_begin(self) -> None:
        super().on_part_begin()
        self._part_bytes = 0

    def on_part_data(self, data: bytes, start: int, end: int) -> None:
        if self._current_part.file is not None:
            self._part_bytes += end - start
            if self._part_bytes > self._file_limit:
                raise TooLarge(
                    f"A file is larger than the limit of {self._file_limit} bytes; nothing was taken.",
                    {"limit": self._file_limit},
                )
        super().on_part_data(data, start, end)


async def authorize_upload(services: "Services", actor: Actor, project: str, permission: Permission) -> None:
    """Check the caller may upload before reading the body, then release the database connection, so a long
    upload neither streams in for nobody nor holds a pooled connection open."""
    await services.projects.require(actor, project, permission)
    await services.release_connection()


async def _counted(request: Request, limit: int) -> AsyncGenerator[bytes]:
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > limit:
            raise TooLarge(f"The upload is larger than {limit} bytes in total; split it.", {"limit": limit})
        yield chunk


async def parse_multipart[M: BaseModel](
    request: Request, field: str, model: type[M], file_limit: int, request_limit: int
) -> tuple[M, dict[int, UploadFile]]:
    if not request.headers.get("content-type", "").startswith("multipart/form-data"):
        raise InvalidInput(f"Send multipart/form-data with a JSON field {field!r} and parts file0, file1, …")
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > request_limit:
        raise TooLarge(f"The upload is larger than {request_limit} bytes in total; split it.", {"limit": request_limit})
    try:
        form = await _LimitedParser(request, _counted(request, request_limit), file_limit).parse()
    except MultiPartException as exc:
        raise InvalidInput(f"The multipart body is not valid: {exc.message}") from exc
    except OSError as exc:  # temporary storage full or failing
        raise StorageFailed("The server could not store the upload; tell the admin (storage).") from exc
    raw = form.get(field)
    if not isinstance(raw, str):
        await form.close()
        raise InvalidInput(f"The multipart field {field!r} (JSON) is missing.")
    try:
        meta = model.model_validate_json(raw)
    except ValidationError as exc:
        await form.close()
        problems = [{"where": ".".join(str(p) for p in e["loc"]), "message": e["msg"]} for e in exc.errors()][:20]
        raise InvalidInput(f"The {field} JSON is not valid; see details.", {"problems": problems}) from exc
    parts: dict[int, UploadFile] = {}
    for key, value in form.multi_items():
        if key.startswith("file") and key[4:].isdigit() and isinstance(value, UploadFile):
            parts[int(key[4:])] = value
    return meta, parts


def as_streams(parts: dict[int, UploadFile]) -> dict[int, BinaryIO]:
    return {index: part.file for index, part in parts.items()}


def named_streams(parts: dict[int, UploadFile]) -> list[tuple[str, BinaryIO]]:
    """Build and run files in part order, named by their upload file name."""
    return [
        ((part.filename or f"file{index}").rsplit("/", 1)[-1].rsplit("\\", 1)[-1], part.file)
        for index, part in sorted(parts.items())
    ]


def multipart_openapi(field: str, description: str) -> dict[str, Any]:
    return {
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": [field],
                        "properties": {
                            field: {"type": "string", "description": description},
                            "file0": {
                                "type": "string",
                                "format": "binary",
                                "description": "First file part; then file1, …",
                            },
                        },
                    }
                }
            },
        }
    }
