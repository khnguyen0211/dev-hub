"""File routes: push, delete, revisions, tree, versions, line slices, raw download, search."""

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse

from app.api.deps import ActorDep, ServicesDep
from app.api.downloads import file_response
from app.api.uploads import as_streams, authorize_upload, multipart_openapi, parse_multipart
from app.modules.files.schemas import (
    DeleteIn,
    FileVersionOut,
    LinesOut,
    MoveIn,
    PushManifest,
    PushResult,
    RevisionOut,
    SearchOut,
    TreeOut,
)
from app.modules.projects.domain import Permission

router = APIRouter(prefix="/api/v1/projects/{project}", tags=["files"])


@router.post(
    "/pushes",
    response_model=PushResult,
    openapi_extra=multipart_openapi(
        "manifest",
        "PushManifest as JSON; parts file<i> hold the content of manifest.files[i] for every added or changed file",
    ),
)
async def push(project: str, request: Request, actor: ActorDep, services: ServicesDep) -> PushResult:
    await authorize_upload(services, actor, project, Permission.WRITE_FILES)
    settings = services.ctx.settings
    manifest, parts = await parse_multipart(
        request, "manifest", PushManifest, settings.max_file_bytes, settings.max_request_bytes
    )
    return await services.files.push(actor, project, manifest, as_streams(parts))


@router.post("/files:delete", response_model=PushResult)
async def delete_files(project: str, data: DeleteIn, actor: ActorDep, services: ServicesDep) -> PushResult:
    return await services.files.delete(actor, project, data)


@router.post("/files:move", response_model=PushResult)
async def move_files(project: str, data: MoveIn, actor: ActorDep, services: ServicesDep) -> PushResult:
    return await services.files.move(actor, project, data)


@router.get("/revisions", response_model=list[RevisionOut])
async def revisions(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    cursor: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=200),
    before: int | None = Query(
        default=None,
        ge=1,
        le=2_147_483_647,
        description="Revisions with a smaller number: the last one of the previous page",
    ),
) -> list[RevisionOut]:
    items, _ = await services.file_reads.revisions(actor, project, cursor, limit, before)
    return items


@router.get("/tree", response_model=TreeOut)
async def tree(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    revision: int | None = None,
    build: str | None = None,
    folder: str | None = None,
    cursor: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=1000),
) -> TreeOut:
    return await services.file_reads.tree(actor, project, revision, build, folder, cursor, limit)


@router.get("/files/versions", response_model=list[FileVersionOut])
async def versions(project: str, path: str, actor: ActorDep, services: ServicesDep) -> list[FileVersionOut]:
    return await services.file_reads.versions(actor, project, path)


@router.get("/files/lines", response_model=LinesOut)
async def lines(
    project: str,
    path: str,
    actor: ActorDep,
    services: ServicesDep,
    revision: int | None = None,
    build: str | None = None,
    version: int | None = None,
    from_line: int = Query(default=1, alias="from", ge=1),
    limit: int = Query(default=200, ge=1, le=400),
) -> LinesOut:
    return await services.file_reads.lines(actor, project, path, revision, build, version, from_line, limit)


@router.get("/files/raw", response_class=FileResponse)
async def raw(
    project: str,
    path: str,
    actor: ActorDep,
    services: ServicesDep,
    revision: int | None = None,
    build: str | None = None,
    version: int | None = None,
) -> FileResponse:
    return file_response(await services.file_reads.raw(actor, project, path, revision, build, version))


@router.get("/search", response_model=SearchOut)
async def search(
    project: str,
    q: str,
    actor: ActorDep,
    services: ServicesDep,
    revision: int | None = None,
    build: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=50),
) -> SearchOut:
    return await services.file_reads.search(actor, project, q, revision, build, limit)
