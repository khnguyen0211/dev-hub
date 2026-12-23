"""File read use cases: tree at a revision, versions, numbered line slices, raw bytes, search, revisions."""

import asyncio
from typing import TYPE_CHECKING

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.files.models import FileVersion
from app.modules.files.repository import FilesRepository
from app.modules.files.schemas import (
    FileEntry,
    FileVersionOut,
    Line,
    LinesOut,
    RevisionOut,
    SearchHit,
    SearchOut,
    TreeOut,
)
from app.modules.files.search_lines import best_lines, search_terms
from app.modules.files.service import FilesService
from app.modules.projects.schemas import ProjectRef
from app.modules.projects.service import ProjectsService
from app.shared.actor import Actor
from app.shared.content_kind import ContentKind
from app.shared.errors import InvalidInput, NotFound
from app.shared.paging import clamp_limit, decode_cursor, encode_cursor
from app.shared.ports import RawFile
from app.shared.text import count_lines, slice_lines

if TYPE_CHECKING:
    from app.services import AppContext

MAX_SLICE = 400


class FileReadsService:
    def __init__(
        self, session: AsyncSession, ctx: "AppContext", projects: ProjectsService, files: FilesService
    ) -> None:
        self.ctx = ctx
        self.projects = projects
        self.files = files
        self.repo = FilesRepository(session)

    async def tree(
        self,
        actor: Actor,
        project: str,
        revision: int | None,
        build: str | None,
        folder: str | None,
        cursor: str | None,
        limit: int | None,
    ) -> TreeOut:
        ref = await self.projects.require(actor, project)
        at = await self.files.resolve_revision(ref, revision, build)
        size = clamp_limit(limit, default=500, maximum=1000)
        rows = await self.repo.files_at(ref.id, at, folder, decode_cursor(cursor), size + 1)
        entries = [_entry(v, author, is_text) for v, author, is_text in rows[:size]]
        next_cursor = encode_cursor(rows[size - 1][0].path) if len(rows) > size else None
        return TreeOut(revision=at, files=entries, next_cursor=next_cursor)

    async def versions(self, actor: Actor, project: str, path: str) -> list[FileVersionOut]:
        ref = await self.projects.require(actor, project)
        history = await self.repo.history(ref.id, path)
        if not history:
            raise NotFound(f"{path} has never existed in {project}.", fix="Use a path that list_files shows.")
        return [
            FileVersionOut(
                version=v.version,
                revision=v.revision_number,
                deleted=v.sha256 is None,
                sha256=v.sha256,
                size=v.size,
                kind=ContentKind(v.kind),
                pushed_by=author,
                pushed_at=v.created_at,
            )
            for v, author in history
        ]

    async def lines(
        self,
        actor: Actor,
        project: str,
        path: str,
        revision: int | None,
        build: str | None,
        version: int | None,
        from_line: int,
        limit: int,
    ) -> LinesOut:
        ref = await self.projects.require(actor, project)
        found = await self._find(ref, path, revision, build, version)
        if found.text_content is None:
            raise InvalidInput(
                f"{path} is not a text file, or is over {self.ctx.settings.text_max_bytes} bytes; dev-hub reads only "
                "such text.",
                fix="Download it with `devhub pull` and open it on your computer.",
            )
        size = max(1, min(limit, MAX_SLICE))
        picked = slice_lines(found.text_content, from_line, size)
        total = count_lines(found.text_content)  # not the stored count: older code counted ends differently
        last = picked[-1][0] if picked else from_line - 1
        return LinesOut(
            path=found.path,
            version=found.version,
            revision=found.revision_number,
            total_lines=total,
            from_line=max(from_line, 1),
            lines=[Line(n=n, text=t) for n, t in picked],
            next_from_line=last + 1 if last < total else None,
            pushed_by=await self._author(found),
            pushed_at=found.created_at,
        )

    async def raw(
        self, actor: Actor, project: str, path: str, revision: int | None, build: str | None, version: int | None
    ) -> RawFile:
        ref = await self.projects.require(actor, project)
        found = await self._find(ref, path, revision, build, version)
        return RawFile(
            await self.ctx.storage.local_path(ref.workspace_id, found.sha256 or ""),
            path.rsplit("/", 1)[-1],
            found.content_type,
        )

    async def search(
        self, actor: Actor, project: str, query: str, revision: int | None, build: str | None, limit: int | None
    ) -> SearchOut:
        ref = await self.projects.require(actor, project)
        if not query.strip() or len(query) > 200:
            raise InvalidInput(
                "The search query is empty or longer than 200 characters.",
                fix="Give a query of 1 to 200 characters, for example: ClearDisplay ack.",
            )
        at = await self.files.resolve_revision(ref, revision, build)
        size = clamp_limit(limit, default=20, maximum=50)
        terms = search_terms(query)
        hits: list[SearchHit] = []
        for found in await self.repo.search(ref.id, at, query, size):
            # In a thread: 50 files of 2 MB take seconds, and this process answers every other request too.
            hits.extend(await asyncio.to_thread(_matching_lines, found, terms))
            if len(hits) >= size:
                break
        return SearchOut(revision=at, query=query, hits=hits[:size])

    async def revisions(
        self, actor: Actor, project: str, cursor: str | None, limit: int | None, before: int | None = None
    ) -> tuple[list[RevisionOut], str | None]:
        ref = await self.projects.require(actor, project)
        if cursor is not None and before is not None:
            raise InvalidInput(
                "Both cursor and before were given; they name a point in two ways.", fix="Give either cursor or before."
            )
        size = clamp_limit(limit)
        after = decode_cursor(cursor)
        rows = await self.repo.revisions(ref.id, int(after) if after is not None else before, size + 1)
        items = [
            RevisionOut(number=r.number, message=r.message, author=r.actor_label, file_count=c, created_at=r.created_at)
            for r, c in rows[:size]
        ]
        return items, encode_cursor(rows[size - 1][0].number) if len(rows) > size else None

    async def _find(
        self, ref: ProjectRef, path: str, revision: int | None, build: str | None, version: int | None
    ) -> FileVersion:
        if version is not None:
            found = await self.repo.file_version(ref.id, path, version)
        else:
            at = await self.files.resolve_revision(ref, revision, build)
            found = await self.repo.file_at(ref.id, path, at)
        if found is None or found.sha256 is None:
            raise NotFound(
                f"{path} is not in {ref.name} at that revision.", fix="Use a path that list_files shows for it."
            )
        return found

    async def _author(self, version: FileVersion) -> str:
        revision = await self.repo.revision(version.project_id, version.revision_number)
        return revision.actor_label if revision else "?"


def _entry(version: FileVersion, author: str, is_text: bool) -> FileEntry:
    return FileEntry(
        path=version.path,
        version=version.version,
        revision=version.revision_number,
        size=version.size,
        sha256=version.sha256 or "",
        is_text=is_text,
        kind=ContentKind(version.kind),
        content_type=version.content_type,
        pushed_by=author,
        pushed_at=version.created_at,
    )


def _matching_lines(found: FileVersion, terms: list[str]) -> list[SearchHit]:
    def hit(line: int, text: str) -> SearchHit:
        return SearchHit(path=found.path, version=found.version, line=line, text=text)

    lines = best_lines(found.text_content or "", terms)
    return [hit(n, line.strip()[:300]) for n, line in lines] or [hit(1, "(matched words spread over lines)")]
