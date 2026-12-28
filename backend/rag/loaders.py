"""Load UTF-8 TOON files through an injected parser, independently of chunking."""

from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from toon_format import loads

from backend.rag.models import IngestionError, LoadedDocument, LoadResult

ToonParser = Callable[[str], dict[str, Any]]


def parse_toon(text: str) -> dict[str, Any]:
    """Reuse the official TOON decoder with its default strict validation."""
    data = loads(text)
    if not isinstance(data, dict):
        raise ValueError("TOON document root must be an object.")
    return data


def load_documents(
    paths: Iterable[str | Path], *, parser: ToonParser = parse_toon,
    root: str | Path | None = None,
) -> LoadResult:
    """Read each distinct file once and report failures without aborting the batch.

    An existing decoder can be supplied instead of the official TOON decoder.
    This module never treats TOON as YAML or executes document content.
    """
    result = LoadResult()
    base = Path(root).resolve() if root is not None else Path.cwd().resolve()
    seen: set[Path] = set()
    for candidate in paths:
        path = Path(candidate).resolve()
        if path in seen:
            continue
        seen.add(path)
        source_path = path.relative_to(base).as_posix() if path.is_relative_to(base) else path.as_posix()
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as error:
            result.errors.append(IngestionError(source_path, "loading", str(error)))
            continue
        try:
            data = parser(text)
            if not isinstance(data, dict):
                raise ValueError("TOON document root must be an object.")
        except Exception as error:
            result.errors.append(IngestionError(source_path, "parsing", str(error)))
            continue
        result.documents.append(LoadedDocument(source_path, data))
    return result


def load_directory(directory: str | Path, *, parser: ToonParser = parse_toon) -> LoadResult:
    """Load TOON sources in deterministic order with paths relative to the corpus."""
    root = Path(directory).resolve()
    if not root.is_dir():
        return LoadResult(errors=[IngestionError(root.as_posix(), "loading", "Corpus directory does not exist.")])
    try:
        paths = sorted(root.rglob("*.toon"))
    except OSError as error:
        return LoadResult(errors=[IngestionError(root.as_posix(), "loading", str(error))])
    return load_documents(paths, parser=parser, root=root)
