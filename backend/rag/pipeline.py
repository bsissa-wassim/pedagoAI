"""Prepare enriched chunks locally; embedding and search stages are absent."""

from pathlib import Path

from backend.rag.chunking import chunk_documents
from backend.rag.loaders import load_directory
from backend.rag.metadata_enricher import DEFAULT_RULES_PATH, EnrichmentResult, enrich_chunks


def prepare_chunks(
    directory: str | Path, *, rules_path: str | Path = DEFAULT_RULES_PATH,
) -> EnrichmentResult:
    loaded = load_directory(directory)
    chunked = chunk_documents(loaded.documents)
    enriched = enrich_chunks(chunked.chunks, rules_path=rules_path)
    enriched.errors = loaded.errors + chunked.errors + enriched.errors
    return enriched
