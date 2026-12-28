"""Idempotent full-corpus synchronization into two local vector collections."""

import argparse
import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from backend.rag.embeddings import (
    EmbeddingConfig, LocalEmbeddings, content_hash, document_text, download_model,
)
from backend.rag.loaders import parse_toon
from backend.rag.metadata_enricher import EnrichedChunk, to_chroma_metadata
from backend.rag.pipeline import prepare_chunks
from backend.rag.vector_store import VectorStore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config" / "vector_index.toon"


@dataclass(frozen=True)
class IndexConfig:
    knowledge_base_path: Path
    applicability_rules_path: Path
    storage_path: Path
    embeddings: EmbeddingConfig
    curriculum_collection: str
    pedagogy_collection: str


@dataclass
class CollectionReport:
    indexed: int = 0
    embedded: int = 0
    metadata_updated: int = 0
    unchanged: int = 0
    deleted: int = 0


@dataclass
class IngestionReport:
    completed: bool = False
    model: str = ""
    dimension: int = 0
    collections: dict[str, CollectionReport] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)


def load_index_config(path: str | Path = DEFAULT_CONFIG_PATH) -> IndexConfig:
    data = parse_toon(Path(path).read_text(encoding="utf-8-sig"))
    model = data["model"]
    for key, value in (("batch_size", data["batch_size"]), ("dimension", model["dimension"]),
                       ("cpu_threads", model["cpu_threads"]), ("max_tokens", model["max_tokens"])):
        if type(value) is not int or value <= 0:
            raise ValueError("Index configuration requires a positive integer: " + key)
    if (type(model["window_overlap_tokens"]) is not int
            or not 0 <= model["window_overlap_tokens"] < model["max_tokens"] - 8):
        raise ValueError("Invalid token overlap configuration.")
    if len(model["revision"]) != 40 or any(c not in "0123456789abcdef" for c in model["revision"]):
        raise ValueError("Model revision must be an immutable commit identifier.")
    embeddings = EmbeddingConfig(
        model_id=model["id"], revision=model["revision"], model_path=PROJECT_ROOT / model["path"],
        dimension=model["dimension"], device=model["device"], cpu_threads=model["cpu_threads"],
        max_tokens=model["max_tokens"], window_overlap_tokens=model["window_overlap_tokens"],
        passage_prefix=model["passage_prefix"], query_prefix=model["query_prefix"],
        text_version=model["text_version"], batch_size=data["batch_size"],
    )
    names = data["collections"]
    if names["curriculum"] == names["pedagogy"]:
        raise ValueError("Curriculum and pedagogy collections must be distinct.")
    return IndexConfig(
        PROJECT_ROOT / data["knowledge_base_path"], PROJECT_ROOT / data["applicability_rules_path"],
        PROJECT_ROOT / data["storage_path"], embeddings, names["curriculum"], names["pedagogy"],
    )


@contextmanager
def _writer_lock(path: Path) -> Iterator[None]:
    path.mkdir(parents=True, exist_ok=True)
    lock = path / "pedagoai_ingestion.lock"
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(str(os.getpid()))
    try:
        yield
    finally:
        lock.unlink()


def _snapshot(config: IndexConfig) -> list[tuple[str, int, int]]:
    paths = sorted(config.knowledge_base_path.rglob("*.toon")) + [config.applicability_rules_path]
    return [(str(path), path.stat().st_size, path.stat().st_mtime_ns) for path in paths]


def _metadata(record: EnrichedChunk, signature: str) -> dict[str, Any]:
    metadata = to_chroma_metadata(record)
    content = json.loads(record.chunk.content)
    contexts = [content["data"]] + [parent["context"] for parent in content["context"]["parents"]]
    for context in contexts:
        if not isinstance(context, dict):
            continue
        country = context.get("country", context.get("scope", {}).get("country"))
        if isinstance(country, str):
            metadata["country"] = country
            break
    metadata["content_hash"] = content_hash(record.chunk.content)
    metadata["embedding_signature"] = signature
    metadata["metadata_hash"] = content_hash(json.dumps(metadata, sort_keys=True, ensure_ascii=False))
    return metadata


def ingest(config: IndexConfig, *, allow_model_download: bool = False) -> IngestionReport:
    report = IngestionReport(model=config.embeddings.model_id, dimension=config.embeddings.dimension)
    try:
        with _writer_lock(config.storage_path):
            snapshot = _snapshot(config)
            prepared = prepare_chunks(config.knowledge_base_path, rules_path=config.applicability_rules_path)
            if prepared.errors:
                report.errors.extend(error.source_path + ": " + error.stage + ": " + error.message for error in prepared.errors)
                return report
            if not prepared.chunks:
                raise ValueError("Empty corpus: synchronization is blocked to protect existing entries.")
            grouped: dict[str, dict[str, EnrichedChunk]] = {
                config.curriculum_collection: {}, config.pedagogy_collection: {},
            }
            for record in prepared.chunks:
                if record.chunk.source_type == "official_curriculum":
                    name = config.curriculum_collection
                elif record.metadata is not None:
                    name = config.pedagogy_collection
                else:
                    raise ValueError("Unsupported source category: " + str(record.chunk.source_type))
                previous = grouped[name].get(record.chunk.chunk_id)
                if previous is not None and previous != record:
                    raise ValueError("Conflicting duplicate chunk identifier.")
                grouped[name][record.chunk.chunk_id] = record
            if allow_model_download:
                download_model(config.embeddings)
            store = VectorStore(config.storage_path, corpus_root=config.knowledge_base_path, dimension=config.embeddings.dimension)
            collections = {name: store.collection(name) for name in grouped}
            embedder = LocalEmbeddings(config.embeddings)
            expected: dict[str, dict[str, dict[str, Any]]] = {}
            stale: dict[str, list[str]] = {}
            for name, records in grouped.items():
                collection = collections[name]
                existing = store.inventory(collection)
                desired = {identifier: _metadata(record, config.embeddings.signature) for identifier, record in records.items()}
                expected[name] = desired
                stale[name] = sorted(set(existing) - set(records))
                stats = report.collections.setdefault(name, CollectionReport())
                pending: list[str] = []
                updates: list[str] = []
                for identifier, metadata in desired.items():
                    old = existing.get(identifier, {})
                    if (old.get("content_hash") != metadata["content_hash"]
                            or old.get("embedding_signature") != metadata["embedding_signature"]):
                        pending.append(identifier)
                    elif old != metadata:
                        updates.append(identifier)
                    else:
                        stats.unchanged += 1
                for start in range(0, len(pending), config.embeddings.batch_size):
                    ids = pending[start:start + config.embeddings.batch_size]
                    embeddings = embedder.embed_documents([document_text(records[identifier]) for identifier in ids])
                    collection.upsert(
                        ids=ids, embeddings=embeddings,
                        documents=[records[identifier].chunk.content for identifier in ids],
                        metadatas=[desired[identifier] for identifier in ids],
                    )
                    stats.embedded += len(ids)
                cleanup = updates + [identifier for identifier in pending
                                     if set(existing.get(identifier, {})) - set(desired[identifier])]
                for start in range(0, len(cleanup), config.embeddings.batch_size):
                    ids = cleanup[start:start + config.embeddings.batch_size]
                    # Chroma merges metadata updates; explicit nulls remove old
                    # keys that have become unknown in the logical metadata.
                    replacement = [
                        {**{key: None for key in set(existing.get(identifier, {})) - set(desired[identifier])},
                         **desired[identifier]}
                        for identifier in ids
                    ]
                    collection.update(ids=ids, metadatas=replacement)
                stats.metadata_updated += len(updates)

            # No deletion is attempted until every collection has been written
            # and verified, and the source snapshot is still current.
            for name, desired in expected.items():
                written = store.inventory(collections[name])
                if any(written.get(identifier) != metadata
                       for identifier, metadata in desired.items()):
                    raise RuntimeError("Write verification failed: " + name)
            if _snapshot(config) != snapshot:
                raise RuntimeError("Source files changed during indexing; obsolete entries were retained.")
            for name, identifiers in stale.items():
                for start in range(0, len(identifiers), config.embeddings.batch_size):
                    ids = identifiers[start:start + config.embeddings.batch_size]
                    collections[name].delete(ids=ids)
                    report.collections[name].deleted += len(ids)
            for name, records in grouped.items():
                if set(store.inventory(collections[name])) != set(records):
                    raise RuntimeError("Final collection membership mismatch: " + name)
                report.collections[name].indexed = collections[name].count()
            manifest = {
                "source_snapshot": snapshot,
                "embedding_signature": config.embeddings.signature,
                "collections": {name: stats.indexed for name, stats in report.collections.items()},
            }
            target = config.storage_path / "ingestion_manifest.json"
            temporary = target.with_suffix(".tmp")
            temporary.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
            temporary.replace(target)
            report.completed = True
    except Exception as error:
        report.errors.append(type(error).__name__ + ": " + str(error))
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument("--download-model", action="store_true", help="Explicitly allow the configured model download.")
    args = parser.parse_args()
    try:
        config = load_index_config(args.config)
        report = ingest(config, allow_model_download=args.download_model)
    except Exception as error:
        report = IngestionReport(errors=[type(error).__name__ + ": " + str(error)])
    print(json.dumps(asdict(report), ensure_ascii=False, indent=2))
    return 0 if report.completed else 1


if __name__ == "__main__":
    raise SystemExit(main())
