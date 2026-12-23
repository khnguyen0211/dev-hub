"""Build and run routes: publish, list, detail, pin, text file lines, download; push run, list, detail, log slices,
download."""

from fastapi import APIRouter, Query, Request
from fastapi.responses import FileResponse, Response

from app.api.deps import ActorDep, ServicesDep, WebSessionDep
from app.api.downloads import file_response
from app.api.uploads import authorize_upload, multipart_openapi, named_streams, parse_multipart
from app.modules.builds.schemas import BuildFileLinesOut, BuildMeta, BuildOut, PinIn
from app.modules.overview.schemas import BuildDetail
from app.modules.projects.domain import Permission
from app.modules.runs.schemas import LogSliceOut, RunMeta, RunOut, RunPage

router = APIRouter(prefix="/api/v1/projects/{project}", tags=["builds and runs"])


@router.get("/builds", response_model=list[BuildOut])
async def list_builds(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    limit: int | None = Query(default=None, ge=1, le=200),
    before: str | None = Query(
        default=None,
        max_length=64,
        description="Builds published before this version: the last one of the previous page",
    ),
) -> list[BuildOut]:
    return await services.overview.builds_with_stats(actor, project, limit, before)


@router.post(
    "/builds",
    response_model=BuildOut,
    status_code=201,
    openapi_extra=multipart_openapi("meta", "BuildMeta as JSON; parts file0… are the build files"),
)
async def publish_build(project: str, request: Request, actor: ActorDep, services: ServicesDep) -> BuildOut:
    await authorize_upload(services, actor, project, Permission.PUBLISH_BUILD)
    settings = services.ctx.settings
    meta, parts = await parse_multipart(
        request, "meta", BuildMeta, settings.max_build_file_bytes, settings.max_request_bytes
    )
    return await services.builds.publish(actor, project, meta, named_streams(parts))


@router.get("/builds/{version}", response_model=BuildDetail)
async def get_build(project: str, version: str, actor: ActorDep, services: ServicesDep) -> BuildDetail:
    return await services.overview.build_detail(actor, project, version)


@router.post("/builds/{version}/pin", response_model=BuildOut)
async def pin_build(project: str, version: str, data: PinIn, actor: ActorDep, services: ServicesDep) -> BuildOut:
    return await services.builds.pin(actor, project, version, data.pinned)


@router.delete("/builds/{version}", status_code=204)
async def delete_build(project: str, version: str, actor: WebSessionDep, services: ServicesDep) -> Response:
    await services.builds.delete(actor, project, version)
    return Response(status_code=204)


@router.get("/builds/{version}/files/{name}/lines", response_model=BuildFileLinesOut)
async def build_file_lines(
    project: str,
    version: str,
    name: str,
    actor: ActorDep,
    services: ServicesDep,
    from_line: int = Query(default=1, alias="from", ge=1),
    limit: int = Query(default=200, ge=1, le=400),
    grep: str | None = Query(default=None, max_length=200),
) -> BuildFileLinesOut:
    return await services.builds.file_lines(actor, project, version, name, from_line, limit, grep)


@router.get("/builds/{version}/files/{name}", response_class=FileResponse)
async def build_file(project: str, version: str, name: str, actor: ActorDep, services: ServicesDep) -> FileResponse:
    return file_response(await services.builds.file(actor, project, version, name))


@router.get("/runs", response_model=RunPage)
async def list_runs(
    project: str,
    actor: ActorDep,
    services: ServicesDep,
    build: str | None = None,
    has_errors: bool | None = None,
    not_pulled: bool | None = None,
    cursor: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=200),
) -> RunPage:
    return await services.runs.list_runs(actor, project, build, has_errors, not_pulled, cursor, limit)


@router.post(
    "/runs",
    response_model=RunOut,
    status_code=201,
    openapi_extra=multipart_openapi("meta", "RunMeta as JSON; parts file0… are logs, env, screenshots"),
)
async def push_run(project: str, request: Request, actor: ActorDep, services: ServicesDep) -> RunOut:
    await authorize_upload(services, actor, project, Permission.PUSH_RUN)
    settings = services.ctx.settings
    meta, parts = await parse_multipart(
        request, "meta", RunMeta, settings.max_run_file_bytes, settings.max_request_bytes
    )
    return await services.runs.push(actor, project, meta, named_streams(parts))


@router.get("/runs/{number}", response_model=RunOut)
async def get_run(project: str, number: int, actor: ActorDep, services: ServicesDep) -> RunOut:
    return await services.runs.get(actor, project, number)


@router.delete("/runs/{number}", status_code=204)
async def delete_run(project: str, number: int, actor: WebSessionDep, services: ServicesDep) -> Response:
    await services.runs.delete(actor, project, number)
    return Response(status_code=204)


@router.get("/runs/{number}/files/{name}/lines", response_model=LogSliceOut)
async def run_lines(
    project: str,
    number: int,
    name: str,
    actor: ActorDep,
    services: ServicesDep,
    from_line: int = Query(default=1, alias="from", ge=1),
    limit: int = Query(default=200, ge=1, le=400),
    grep: str | None = Query(default=None, max_length=200),
) -> LogSliceOut:
    return await services.runs.log_slice(actor, project, number, name, from_line, limit, grep)


@router.get("/runs/{number}/files/{name}", response_class=FileResponse)
async def run_file(project: str, number: int, name: str, actor: ActorDep, services: ServicesDep) -> FileResponse:
    return file_response(await services.runs.file(actor, project, number, name))
