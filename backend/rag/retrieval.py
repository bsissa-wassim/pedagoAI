"""Read-only scoped retrieval with provenance checks and bounded result caches."""

import copy
import json
from collections import OrderedDict
from dataclasses import dataclass, replace
from pathlib import Path
from threading import RLock
from typing import Any

from toon_format import dumps

from backend.rag.embeddings import LocalEmbeddings, content_hash
from backend.rag.ingestion import IndexConfig, _snapshot
from backend.rag.lexical import bm25, reciprocal_rank_fusion, text_values
from backend.rag.metadata_enricher import from_chroma_metadata
from backend.rag.vector_store import VectorStore
from backend.rag.knowledge_graph import KnowledgeGraph
from backend.rag.loaders import parse_toon
from backend.rag.ingestion import PROJECT_ROOT
from schemas.knowledge import DocumentaryResult
from schemas.request import SessionRequest


@dataclass(frozen=True)
class RetrievedHit:
    chunk_id: str
    content: str
    metadata: dict[str, Any]
    distance: float | None = None
    relevance_note: str | None = None
    score: float | None = None
    lexical_score: float | None = None


def filters(*conditions: dict[str, Any]) -> dict[str, Any]:
    return conditions[0] if len(conditions) == 1 else {"$and": list(conditions)}


class RetrievalService:
    def __init__(self, config: IndexConfig, rules: dict[str, Any], *, source_registry: list[dict[str, Any]] | None = None):
        self.config = config
        self.rules = rules
        self.runtime = parse_toon((PROJECT_ROOT / "config/mvp.toon").read_text(encoding="utf-8"))
        self.graph = KnowledgeGraph(PROJECT_ROOT / self.runtime["storage"]["graph"])
        self.registered_sources = {item["id"]: item["path"] for item in source_registry or []}
        if not (config.storage_path / "chroma.sqlite3").is_file():
            raise RuntimeError("Persistent vector index is unavailable; ingestion must finish first.")
        self._stamp()
        self.store = VectorStore(config.storage_path, corpus_root=config.knowledge_base_path, dimension=config.embeddings.dimension)
        existing = {item.name for item in self.store.client.list_collections()}
        names = (config.curriculum_collection, config.pedagogy_collection)
        if not set(names).issubset(existing):
            raise RuntimeError("Required vector collections are unavailable.")
        self.collections = {name: self.store.collection(name) for name in names}
        self.embedder = LocalEmbeddings(config.embeddings)
        self._queries: OrderedDict[str, list[float]] = OrderedDict()
        self._results: OrderedDict[str, list[RetrievedHit]] = OrderedDict()
        self._lock = RLock()

    def _stamp(self) -> str:
        if (self.config.storage_path / "pedagoai_ingestion.lock").exists():
            raise RuntimeError("Index synchronization is in progress.")
        manifest = json.loads((self.config.storage_path / "ingestion_manifest.json").read_text(encoding="utf-8"))
        if (manifest["source_snapshot"] != [list(item) for item in _snapshot(self.config)]
                or manifest["embedding_signature"] != self.config.embeddings.signature):
            raise RuntimeError("The corpus or embedding configuration changed; synchronize the index first.")
        return content_hash(json.dumps(manifest, sort_keys=True))

    def _remember(self, cache: OrderedDict, key: str, value: Any) -> None:
        cache[key] = value
        cache.move_to_end(key)
        while len(cache) > self.rules["cache_size"]:
            cache.popitem(last=False)

    def _vector(self, query: str) -> list[float]:
        with self._lock:
            if query not in self._queries:
                self._remember(self._queries, query, self.embedder.embed_queries([query])[0])
            return self._queries[query]

    def _hit(self, identifier: str, content: str, metadata: dict[str, Any], distance: float | None = None) -> RetrievedHit:
        if (metadata.get("content_hash") != content_hash(content)
                or metadata.get("embedding_signature") != self.config.embeddings.signature):
            raise ValueError("Vector result provenance or embedding signature failed verification.")
        logical = from_chroma_metadata(metadata)
        if logical.get("chunk_id") != identifier:
            raise ValueError("Vector result chunk identifier mismatch.")
        if self.registered_sources and self.registered_sources.get(logical.get("document_id")) != "knowledge_base/" + logical["source_path"]:
            raise ValueError("Vector result is not a registered documentary source.")
        source = (self.config.knowledge_base_path / logical["source_path"]).resolve()
        if not source.is_relative_to(self.config.knowledge_base_path.resolve()) or not source.is_file():
            raise ValueError("Vector result has an invalid local source path.")
        return RetrievedHit(identifier, content, logical, distance)

    def get(self, name: str, where: dict[str, Any], *, limit: int | None = None) -> list[RetrievedHit]:
        self._stamp()
        result = self.collections[name].get(where=where, include=["documents", "metadatas"], limit=limit)
        return [self._hit(identifier, result["documents"][i], result["metadatas"][i]) for i, identifier in enumerate(result["ids"])]

    def search(self, name: str, query: str, where: dict[str, Any], *, limit: int) -> list[RetrievedHit]:
        stamp = self._stamp()
        inventory = self.store.inventory(self.collections[name])
        fingerprint = content_hash(json.dumps(inventory, sort_keys=True))
        key = json.dumps([stamp, fingerprint, name, query, where, limit], sort_keys=True)
        with self._lock:
            if key in self._results:
                return copy.deepcopy(self._results[key])
        if not inventory:
            return []
        result = self.collections[name].query(
            query_embeddings=[self._vector(query)], where=where,
            n_results=min(limit, len(inventory)), include=["documents", "metadatas", "distances"],
        )
        hits = [self._hit(identifier, result["documents"][0][i], result["metadatas"][0][i], result["distances"][0][i])
                for i, identifier in enumerate(result["ids"][0])]
        lexical_config = self.rules.get("bm25", {})
        if lexical_config.get("enabled"):
            scoped = self.get(name, where)
            lexical = bm25(query, {hit.chunk_id: text_values(json.loads(hit.content)["data"]) for hit in scoped},
                           k1=lexical_config["k1"], b=lexical_config["b"])
            by_id = {hit.chunk_id: hit for hit in scoped}
            by_id.update({hit.chunk_id: hit for hit in hits})
            fused = reciprocal_rank_fusion([[hit.chunk_id for hit in hits], [identifier for identifier, _ in lexical]], k=lexical_config["rrf_k"])
            lexical_scores = dict(lexical)
            hits = [replace(by_id[identifier], score=score, lexical_score=lexical_scores.get(identifier)) for identifier, score in fused[:limit]]
        if self._stamp() != stamp:
            raise RuntimeError("The index changed during retrieval; retry the request.")
        with self._lock:
            self._remember(self._results, key, copy.deepcopy(hits))
        return hits

    def curriculum_scope(self, request: SessionRequest) -> dict[str, Any]:
        return filters({"country": self.rules["country"]}, {"grade": request.grade}, {"subject": request.subject})

    def load_curriculum(self, request: SessionRequest) -> list[RetrievedHit]:
        return self.get(self.config.curriculum_collection, filters(self.curriculum_scope(request), {"chunk_type": "document"}), limit=1)

    def retrieve_curriculum(self, request: SessionRequest, query: str | None = None) -> list[RetrievedHit]:
        return self.search(
            self.config.curriculum_collection, query or request.topic,
            filters(self.curriculum_scope(request), {"chunk_type": "learning_objective"}),
            limit=self.rules["curriculum_top_k"],
        )

    def assessment(self, request: SessionRequest) -> list[RetrievedHit]:
        return self.get(self.config.curriculum_collection,
                        filters(self.curriculum_scope(request), {"chunk_type": "assessment_criterion"}))

    def units(self, request: SessionRequest, unit_ids: list[str]) -> list[RetrievedHit]:
        if not unit_ids:
            return []
        return self.get(self.config.curriculum_collection, filters(
            self.curriculum_scope(request), {"chunk_type": "unit"}, {"unit_id": {"$in": unit_ids}},
        ))

    def retrieve_pedagogy(self, request: SessionRequest, query: str) -> list[RetrievedHit]:
        hits = self.search(
            self.config.pedagogy_collection, query,
            filters({"country": self.rules["country"]}, {"grade": request.grade},
                    {"chunk_type": {"$in": ["strategy", "method", "concept", "cognitive_level"]}}),
            limit=self.rules["candidate_pool"],
        )
        resources = {self.rules["resource_aliases"].get(value, value) for value in request.resources or []}
        profile = self.rules["profile_aliases"].get(request.class_profile, request.class_profile) if isinstance(request.class_profile, str) else None
        ranked: list[tuple[float, RetrievedHit]] = []
        for hit in hits:
            metadata = hit.metadata
            if hit.distance is not None and hit.distance > self.rules["max_distance"] and not hit.lexical_score:
                continue
            grades, subjects = metadata.get("applicable_grades"), metadata.get("applicable_subjects")
            if grades is not None and request.grade not in grades:
                continue
            if subjects is not None and request.subject not in subjects:
                continue
            required = metadata.get("required_resources")
            if required and request.resources is not None and not set(required).issubset(resources):
                continue
            preference = 0.02 if profile and profile in (metadata.get("class_profiles") or []) else 0.0
            duration = metadata.get("suggested_duration_minutes")
            preference += 0.01 if duration and duration <= request.duration_minutes else 0.0
            note = "Candidat hybride lexical/vectoriel, sans garantie d'adéquation pédagogique."
            if preference:
                note += " Préférences de profil ou de durée compatibles."
            if required is None or metadata.get("prerequisites") is None:
                note += " Ressources indispensables ou prérequis non établis."
            base = -hit.score if hit.score is not None else hit.distance if hit.distance is not None else 1.0
            ranked.append((base - preference, replace(hit, relevance_note=note)))
        return [hit for _, hit in sorted(ranked, key=lambda item: item[0])[:self.rules["pedagogy_top_k"]]]

    def get_source(self, request: SessionRequest, source_id: str) -> list[RetrievedHit]:
        for name in (self.config.curriculum_collection, self.config.pedagogy_collection):
            where = self.curriculum_scope(request) if name == self.config.curriculum_collection else filters(
                {"country": self.rules["country"]}, {"grade": request.grade},
            )
            hits = self.get(name, filters(where, {"chunk_id": source_id}), limit=1)
            if not hits:
                hits = self.get(name, filters(where, {"document_id": source_id}, {"chunk_type": "document"}), limit=1)
            hits = [hit for hit in hits if hit.metadata.get("applicable_subjects") is None or request.subject in hit.metadata["applicable_subjects"]]
            if hits:
                return hits
        return []

    def documentary(self, hit: RetrievedHit, *, data_override: dict[str, Any] | None = None) -> DocumentaryResult | None:
        text = dumps(data_override if data_override is not None else json.loads(hit.content)["data"])
        if len(text) > self.rules["max_result_chars"]:
            return None
        excluded = {"field_provenance", "metadata_hash", "embedding_signature", "content_hash", "source_ref", "applicability_policy"}
        metadata = {key: value for key, value in hit.metadata.items() if key not in excluded and value not in (None, [], {}, "")}
        return DocumentaryResult(
            chunk_id=hit.chunk_id, content=text, source_path=metadata["source_path"],
            source_type=metadata["source_type"], metadata=metadata, distance=hit.distance,
            score=hit.score,
            source_ref={"source_path": metadata["source_path"], "document_id": metadata["document_id"],
                        "chunk_id": hit.chunk_id, "pdf_page": metadata.get("pdf_page"), "printed_page": metadata.get("printed_page")},
            printed_page=metadata.get("printed_page"),
            relevance_note=hit.relevance_note,
        )

    def query_knowledge_graph(self, request: SessionRequest, chunk_ids: list[str]) -> dict[str, Any]:
        valid = [identifier for identifier in chunk_ids[:8] if self.get_source(request, identifier)]
        limits = self.runtime["limits"]
        return self.graph.query(valid, subject=request.subject, grade=request.grade,
                                max_hops=limits["graph_max_hops"], max_nodes=limits["graph_max_nodes"],
                                max_edges=limits["graph_max_edges"])
