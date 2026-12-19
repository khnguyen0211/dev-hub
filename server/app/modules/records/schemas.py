"""Values the records module hands to builds and runs, and the line model both lines endpoints answer."""

from dataclasses import dataclass

from pydantic import BaseModel

from app.shared.content_kind import ContentKind


class LogLine(BaseModel):
    """One numbered line of a stored text file (run logs, build files)."""

    n: int
    text: str


@dataclass(frozen=True, slots=True)
class StagedFile:
    """A file of a build or a run, stored and measured, not yet recorded in a table."""

    name: str
    sha256: str
    size: int
    content_type: str
    kind: ContentKind
    line_count: int | None  # text files only
    error_count: int  # 0 unless the policy counts errors and the file is text

    @property
    def is_text(self) -> bool:
        return self.kind is ContentKind.TEXT


@dataclass(frozen=True, slots=True)
class RecordFileRef:
    """What the reader needs of a recorded file: its name, blob, kind and (when known) line count."""

    name: str
    sha256: str
    kind: str
    line_count: int | None


@dataclass(frozen=True, slots=True)
class TextSlice:
    total_lines: int
    from_line: int
    lines: list[LogLine]
    next_from_line: int | None
