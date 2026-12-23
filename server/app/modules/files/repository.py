"""Queries of the files module. Callers pass a project id already checked by ProjectsService.require."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.modules.files.models import FileVersion, Revision
from app.shared.names import name_key


@dataclass(frozen=True, slots=True)
class StoredContent:
    """A version's content: a blob (sha256 None for a deletion) and, for text files, its text."""

    sha256: str | None
    size: int
    content_type: str
    text_content: str | None = None
    line_count: int | None = None
    kind: str = "binary"  # ContentKind of shared/content_kind.py; a deletion keeps the default


@dataclass(frozen=True, slots=True)
class NewVersion:
    path: str
    folder_id: UUID
    version: int
    content: StoredContent


@dataclass(frozen=True, slots=True)
class NewRevision:
    project_id: UUID
    number: int
    message: str
    actor_label: str
    user_id: UUID
    device_id: UUID | None
    client_key: str | None


KEY_CHUNK = 10_000  # bound parameters per statement, well below the 32767 asyncpg accepts


class FilesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def add_revision(self, revision: NewRevision, versions: list[NewVersion]) -> Revision:
        """Inserts one revision, then its file versions (flushed: the models declare no relationship, so the unit
        of work does not order the inserts by foreign key). Raises IntegrityError on a duplicate number or key."""
        row = Revision(
            project_id=revision.project_id,
            number=revision.number,
            message=revision.message,
            actor_label=revision.actor_label,
            user_id=revision.user_id,
            device_id=revision.device_id,
            client_key=revision.client_key,
        )
        self.session.add(row)
        await self.session.flush()
        self.session.add_all(
            FileVersion(
                project_id=revision.project_id,
                path=v.path,
                path_key=name_key(v.path),
                folder_id=v.folder_id,
                version=v.version,
                revision_id=row.id,
                revision_number=revision.number,
                sha256=v.content.sha256,
                size=v.content.size,
                content_type=v.content.content_type,
                kind=v.content.kind,
                text_content=v.content.text_content,
                line_count=v.content.line_count,
            )
            for v in versions
        )
        return row

    async def newest_revision(self, project_id: UUID) -> int:
        number = await self.session.scalar(select(func.max(Revision.number)).where(Revision.project_id == project_id))
        return number or 0

    async def revision_by_key(self, project_id: UUID, client_key: str) -> Revision | None:
        return await self.session.scalar(
            select(Revision).where(Revision.project_id == project_id, Revision.client_key == client_key)
        )

    async def versions_of_revision(self, revision_id: UUID) -> list[FileVersion]:
        return list(
            (
                await self.session.scalars(
                    select(FileVersion)
                    .where(FileVersion.revision_id == revision_id)
                    .order_by(FileVersion.path.collate("C"))  # the order of the first answer (code points)
                )
            ).all()
        )

    async def contents_at(self, project_id: UUID, paths: list[str], revision: int) -> dict[str, tuple[int, str | None]]:
        """path → version and SHA-256 at `revision` (None: deleted); a path that did not exist then is missing."""
        if not paths:
            return {}
        query = (
            select(FileVersion.path, FileVersion.version, FileVersion.sha256)
            .where(
                FileVersion.project_id == project_id,
                FileVersion.path.in_(paths),
                FileVersion.revision_number <= revision,
            )
            .order_by(FileVersion.path, FileVersion.version.desc())
            .ext(distinct_on(FileVersion.path))
        )
        return {path: (version, sha256) for path, version, sha256 in (await self.session.execute(query)).all()}

    async def newest_versions(
        self, project_id: UUID, paths: list[str], with_text: bool = False
    ) -> dict[str, FileVersion]:
        """The newest version (live or deletion) of each given path; its text only when asked for."""
        if not paths:
            return {}
        query = (
            select(FileVersion)
            .where(FileVersion.project_id == project_id, FileVersion.path.in_(paths))
            .order_by(FileVersion.path, FileVersion.version.desc())
            .ext(distinct_on(FileVersion.path))
        )
        if with_text:
            query = query.options(undefer(FileVersion.text_content))
        return {v.path: v for v in await self.session.scalars(query)}

    async def live_paths_by_key(self, project_id: UUID, keys: list[str]) -> dict[str, str]:
        """key → path of the newest version of each path whose name key is in `keys`, when it is not a deletion.

        In chunks: a push of 2000 deep paths can name more keys than one statement may bind (asyncpg: 32767)."""
        found: dict[str, str] = {}
        for start in range(0, len(keys), KEY_CHUNK):
            query = (
                select(FileVersion.path, FileVersion.path_key, FileVersion.sha256)
                .where(FileVersion.project_id == project_id, FileVersion.path_key.in_(keys[start : start + KEY_CHUNK]))
                .order_by(FileVersion.path, FileVersion.version.desc())
                .ext(distinct_on(FileVersion.path))
            )
            rows = (await self.session.execute(query)).all()
            found.update({key: path for path, key, sha256 in rows if sha256 is not None})
        return found

    def _as_of(self, project_id: UUID, revision: int):  # type: ignore[no-untyped-def]
        """Subquery: the newest version of every path at `revision` (deletions included)."""
        return (
            select(FileVersion.id, FileVersion.path, FileVersion.sha256)  # an entity here would bring its text along
            .where(FileVersion.project_id == project_id, FileVersion.revision_number <= revision)
            .order_by(FileVersion.path, FileVersion.version.desc())
            .ext(distinct_on(FileVersion.path))
            .subquery()
        )

    async def files_at(
        self, project_id: UUID, revision: int, folder: str | None, after_path: str | None, limit: int
    ) -> list[tuple[FileVersion, str, bool]]:
        """Live files at `revision`, each with who pushed that version (a label) and whether it has text."""
        snap = self._as_of(project_id, revision)
        query = (
            select(FileVersion, Revision.actor_label, FileVersion.text_content.is_not(None))
            .join(snap, snap.c.id == FileVersion.id)
            .join(Revision, Revision.id == FileVersion.revision_id)
            .where(snap.c.sha256.is_not(None))
        )
        if folder:  # names ignore letter case (D10.4): `logs` lists `Logs/`
            query = query.where(FileVersion.path_key.startswith(name_key(folder.rstrip("/")) + "/", autoescape=True))
        if after_path:
            query = query.where(FileVersion.path > after_path)
        rows = await self.session.execute(query.order_by(FileVersion.path).limit(limit))
        return [(v, a, t) for v, a, t in rows.all()]

    async def count_at(self, project_id: UUID, revision: int) -> int:
        snap = self._as_of(project_id, revision)
        return await self.session.scalar(select(func.count()).select_from(snap).where(snap.c.sha256.is_not(None))) or 0

    async def file_at(self, project_id: UUID, path: str, revision: int) -> FileVersion | None:
        return await self.session.scalar(
            select(FileVersion)
            .options(undefer(FileVersion.text_content))
            .where(
                FileVersion.project_id == project_id, FileVersion.path == path, FileVersion.revision_number <= revision
            )
            .order_by(FileVersion.version.desc())
            .limit(1)
        )

    async def file_version(self, project_id: UUID, path: str, version: int) -> FileVersion | None:
        return await self.session.scalar(
            select(FileVersion)
            .options(undefer(FileVersion.text_content))
            .where(FileVersion.project_id == project_id, FileVersion.path == path, FileVersion.version == version)
        )

    async def history(self, project_id: UUID, path: str) -> list[tuple[FileVersion, str]]:
        rows = await self.session.execute(
            select(FileVersion, Revision.actor_label)
            .join(Revision, Revision.id == FileVersion.revision_id)
            .where(FileVersion.project_id == project_id, FileVersion.path == path)
            .order_by(FileVersion.version.desc())
        )
        return [(v, a) for v, a in rows.all()]

    async def search(self, project_id: UUID, revision: int, query: str, limit: int) -> list[FileVersion]:
        snap = self._as_of(project_id, revision)
        tsquery = func.websearch_to_tsquery("simple", query)
        stmt = (
            select(FileVersion)
            .options(undefer(FileVersion.text_content))
            .join(snap, snap.c.id == FileVersion.id)
            .where(snap.c.sha256.is_not(None), FileVersion.search.bool_op("@@")(tsquery))
            .order_by(func.ts_rank(FileVersion.search, tsquery).desc(), FileVersion.path)
            .limit(limit)
        )
        return list((await self.session.scalars(stmt)).all())

    async def revisions(self, project_id: UUID, before: int | None, limit: int) -> list[tuple[Revision, int]]:
        count = (
            select(func.count(FileVersion.id))
            .where(FileVersion.revision_id == Revision.id)
            .correlate(Revision)
            .scalar_subquery()
        )
        query = select(Revision, count).where(Revision.project_id == project_id)
        if before is not None:
            query = query.where(Revision.number < before)
        rows = await self.session.execute(query.order_by(Revision.number.desc()).limit(limit))
        return [(r, c) for r, c in rows.all()]

    async def revision(self, project_id: UUID, number: int) -> Revision | None:
        return await self.session.scalar(
            select(Revision).where(Revision.project_id == project_id, Revision.number == number)
        )
