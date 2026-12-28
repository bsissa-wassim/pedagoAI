"""JSON-compatible ingestion records shared by loaders and chunkers."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class LoadedDocument:
    source_path: str
    data: dict[str, Any]


@dataclass(frozen=True)
class IngestionError:
    source_path: str
    stage: str
    message: str


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    document_id: str | None
    source_type: str | None
    subject: str | None
    grade: int | None
    language: str | None
    unit_id: str | None
    chunk_type: str
    title: str | None
    content: str
    source_path: str
    pdf_page: int | None
    printed_page: int | None


@dataclass
class LoadResult:
    documents: list[LoadedDocument] = field(default_factory=list)
    errors: list[IngestionError] = field(default_factory=list)


@dataclass
class ChunkingResult:
    chunks: list[Chunk] = field(default_factory=list)
    errors: list[IngestionError] = field(default_factory=list)
