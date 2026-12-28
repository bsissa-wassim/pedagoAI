"""Local persistent Chroma collections with explicit caller-supplied embeddings."""

from pathlib import Path
from typing import Any


class VectorStore:
    def __init__(self, path: Path, *, corpus_root: Path, dimension: int):
        import chromadb
        from chromadb.config import Settings

        self.client = chromadb.PersistentClient(
            path=str(path), settings=Settings(anonymized_telemetry=False, allow_reset=False),
        )
        self.corpus_root = str(corpus_root.resolve())
        self.dimension = dimension

    def collection(self, name: str) -> Any:
        existing = {item.name if hasattr(item, "name") else str(item) for item in self.client.list_collections()}
        if name in existing:
            collection = self.client.get_collection(name, embedding_function=None)
            metadata = collection.metadata or {}
            if (metadata.get("pedagoai_managed") is not True
                    or metadata.get("corpus_root") != self.corpus_root
                    or metadata.get("embedding_dimension") != self.dimension):
                raise ValueError("Collection ownership, corpus or embedding dimension mismatch: " + name)
            return collection
        return self.client.create_collection(
            name=name, embedding_function=None,
            metadata={"pedagoai_managed": True, "corpus_root": self.corpus_root,
                      "embedding_dimension": self.dimension, "hnsw:space": "cosine"},
        )

    @staticmethod
    def inventory(collection: Any) -> dict[str, dict[str, Any]]:
        result = collection.get(include=["metadatas"])
        return dict(zip(result["ids"], (metadata or {} for metadata in result["metadatas"])))
