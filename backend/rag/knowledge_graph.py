"""Provenance-preserving local SQLite graph built from existing semantic chunks."""

import hashlib
import json
import sqlite3
from collections import deque
from pathlib import Path
from typing import Any

from backend.rag.ingestion import PROJECT_ROOT, _snapshot, load_index_config
from backend.rag.loaders import parse_toon
from backend.rag.metadata_enricher import EnrichedChunk
from backend.rag.pipeline import prepare_chunks

NODE_TYPES = {
    "unit": "CurriculumUnit", "learning_objective": "LearningObjective", "concept": "Concept",
    "cognitive_level": "BloomLevel", "strategy": "PedagogicalStrategy", "method": "AssessmentMethod",
    "assessment_criterion": "AssessmentCriterion",
}
RELATIONS = {"HAS_SUBJECT", "HAS_UNIT", "HAS_OBJECTIVE", "REQUIRES", "DEVELOPS", "RELATES_TO",
             "TARGETS_COGNITIVE_LEVEL", "SUPPORTS", "MEASURES", "USES_RESOURCE"}


def _key(kind: str, text: str) -> str:
    return kind.lower() + ":" + hashlib.sha256(text.encode("utf-8")).hexdigest()[:24]


def graph_path() -> Path:
    config = parse_toon((PROJECT_ROOT / "config/mvp.toon").read_text(encoding="utf-8"))
    return PROJECT_ROOT / config["storage"]["graph"]


def build_knowledge_graph(records: list[EnrichedChunk], path: Path, *, source_snapshot: list[Any]) -> dict[str, int]:
    nodes: dict[str, dict[str, Any]] = {}
    edges: dict[str, dict[str, Any]] = {}
    chunks: dict[str, str] = {}
    pending: list[tuple[str, str, str, dict[str, Any]]] = []

    def node(identifier: str, kind: str, label: str, record: EnrichedChunk) -> str:
        chunk = record.chunk
        proof = {"chunk_id": chunk.chunk_id, "source_path": chunk.source_path, "source_type": chunk.source_type,
                 "pdf_page": chunk.pdf_page, "printed_page": chunk.printed_page}
        item = nodes.setdefault(identifier, {"id": identifier, "type": kind, "label": label,
                                             "subjects": [], "grades": [], "provenance": []})
        subjects = (record.metadata or {}).get("applicable_subjects") or ([chunk.subject] if chunk.subject else [])
        item["subjects"] = sorted(set(item["subjects"] + subjects))
        item["grades"] = sorted(set(item["grades"] + ([chunk.grade] if chunk.grade is not None else [])))
        if proof not in item["provenance"]:
            item["provenance"].append(proof)
        return identifier

    def edge(source: str, target: str, kind: str, record: EnrichedChunk, *, origin: str = "extracted", proposed: bool = False) -> None:
        identifier = _key("edge", json.dumps([source, kind, target], ensure_ascii=False))
        proof = {"chunk_id": record.chunk.chunk_id, "source_path": record.chunk.source_path,
                 "source_type": record.chunk.source_type, "metadata_origin": origin,
                 "annotation_status": "proposed" if proposed else "verified"}
        item = edges.setdefault(identifier, {"id": identifier, "source": source, "target": target,
                                             "type": kind, "provenance": []})
        if proof not in item["provenance"]:
            item["provenance"].append(proof)

    for record in records:
        chunk = record.chunk
        data = json.loads(chunk.content)["data"]
        data = data if isinstance(data, dict) else {"description": data}
        kind = NODE_TYPES.get(chunk.chunk_type, "LearningResource")
        identifier = data.get("id") or (chunk.document_id if chunk.chunk_type == "document" else chunk.chunk_id)
        chunks[chunk.chunk_id] = node(identifier, kind, chunk.title or str(data.get("description", identifier)), record)

    for record in records:
        chunk = record.chunk
        payload = json.loads(chunk.content)
        data = payload["data"]
        if not isinstance(data, dict):
            continue
        current = chunks[chunk.chunk_id]
        if chunk.grade is not None:
            grade = node("grade:" + str(chunk.grade), "Grade", str(chunk.grade), record)
            subjects = (record.metadata or {}).get("applicable_subjects") or ([chunk.subject] if chunk.subject else [])
            for subject in subjects:
                subject_id = node(subject, "Subject", subject, record)
                edge(grade, subject_id, "HAS_SUBJECT", record)
                if chunk.chunk_type == "unit":
                    edge(subject_id, current, "HAS_UNIT", record)
        if chunk.chunk_type == "learning_objective":
            for parent in reversed(payload["context"]["parents"]):
                if parent["chunk_type"] == "unit":
                    edge(chunks[parent["chunk_id"]], current, "HAS_OBJECTIVE", record)
                    break
        competency = data.get("competency_component")
        if isinstance(competency, str):
            target = node(_key("Competency", str(chunk.subject) + competency), "Competency", competency, record)
            edge(current, target, "DEVELOPS", record)
        for text in data.get("contents", []):
            if isinstance(text, str):
                target = node(_key("Concept", str(chunk.subject) + text), "Concept", text, record)
                edge(current, target, "RELATES_TO", record)
        prerequisites = data.get("prerequisites_ar", data.get("prerequisites"))
        for text in prerequisites if isinstance(prerequisites, list) else [prerequisites] if isinstance(prerequisites, str) else []:
            target = node(_key("Concept", str(chunk.subject) + text), "Concept", text, record)
            edge(current, target, "REQUIRES", record)
        resources = data.get("materials_ar", data.get("resources_ar", []))
        for text in resources if isinstance(resources, list) else []:
            if isinstance(text, str):
                target = node(_key("LearningResource", text), "LearningResource", text, record)
                edge(current, target, "USES_RESOURCE", record)
        for field, kind in (("bloom_level_id", "TARGETS_COGNITIVE_LEVEL"), ("curriculum_unit_id", "RELATES_TO"),
                            ("method_id", "RELATES_TO")):
            if isinstance(data.get(field), str):
                pending.append((current, data[field], kind, {"record": record, "proposed": False}))
        for identifier in data.get("strategy_ids", []):
            pending.append((current, identifier, "RELATES_TO", {"record": record, "proposed": False}))
        for relation in data.get("graph_relations", []):
            kind = str(relation.get("type", "")).upper()
            if kind in RELATIONS:
                pending.append((relation.get("from"), relation.get("to"), kind, {"record": record, "proposed": True}))
    skipped = 0
    for source, target, kind, context in pending:
        if source in nodes and target in nodes:
            edge(source, target, kind, context["record"], proposed=context["proposed"])
        else:
            skipped += 1
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.executescript("""
            CREATE TABLE IF NOT EXISTS nodes(id TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS edges(id TEXT PRIMARY KEY, source TEXT, target TEXT, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS node_sources(node_id TEXT, chunk_id TEXT, PRIMARY KEY(node_id, chunk_id));
            CREATE TABLE IF NOT EXISTS graph_meta(key TEXT PRIMARY KEY, value TEXT);
        """)
        connection.execute("DELETE FROM node_sources")
        connection.execute("DELETE FROM edges")
        connection.execute("DELETE FROM nodes")
        connection.executemany("INSERT INTO nodes VALUES (?,?)", [(key, json.dumps(value, ensure_ascii=False)) for key, value in nodes.items()])
        connection.executemany("INSERT INTO edges VALUES (?,?,?,?)", [(key, value["source"], value["target"], json.dumps(value, ensure_ascii=False)) for key, value in edges.items()])
        connection.executemany("INSERT INTO node_sources VALUES (?,?)", [(key, proof["chunk_id"]) for key, value in nodes.items() for proof in value["provenance"]])
        connection.execute("INSERT OR REPLACE INTO graph_meta VALUES ('source_snapshot',?)", (json.dumps(source_snapshot),))
    return {"nodes": len(nodes), "edges": len(edges), "unresolved_relations_skipped": skipped}


class KnowledgeGraph:
    def __init__(self, path: Path | None = None):
        self.path = path or graph_path()

    def available(self) -> bool:
        return self.path.is_file()

    def query(self, chunk_ids: list[str], *, subject: str, grade: int, max_hops: int = 1,
              max_nodes: int = 20, max_edges: int = 24) -> dict[str, Any]:
        if not self.available():
            return {"nodes": [], "edges": [], "limitations": ["Knowledge graph unavailable."]}
        with sqlite3.connect(self.path) as connection:
            snapshot = connection.execute("SELECT value FROM graph_meta WHERE key='source_snapshot'").fetchone()
            if not snapshot or json.loads(snapshot[0]) != [list(item) for item in _snapshot(load_index_config())]:
                return {"nodes": [], "edges": [], "limitations": ["Knowledge graph is outdated; rebuild required."]}
            placeholders = ",".join("?" for _ in chunk_ids)
            if not placeholders:
                return {"nodes": [], "edges": [], "limitations": []}
            seeds = [row[0] for row in connection.execute("SELECT DISTINCT node_id FROM node_sources WHERE chunk_id IN (" + placeholders + ") ORDER BY node_id", chunk_ids)]
            queue = deque((identifier, 0) for identifier in seeds)
            selected: dict[str, dict[str, Any]] = {}
            relations: dict[str, dict[str, Any]] = {}
            while queue and len(selected) < max_nodes:
                identifier, depth = queue.popleft()
                if identifier in selected:
                    continue
                row = connection.execute("SELECT payload FROM nodes WHERE id=?", (identifier,)).fetchone()
                if not row:
                    continue
                item = json.loads(row[0])
                if item["subjects"] and subject not in item["subjects"] or item["grades"] and grade not in item["grades"]:
                    continue
                item["provenance"] = sorted(item["provenance"], key=lambda proof: proof["chunk_id"] not in chunk_ids)[:3]
                selected[identifier] = item
                if depth < max_hops:
                    for row in connection.execute("SELECT payload FROM edges WHERE source=? OR target=? ORDER BY id", (identifier, identifier)):
                        relation = json.loads(row[0])
                        relations[relation["id"]] = relation
                        neighbor = relation["target"] if relation["source"] == identifier else relation["source"]
                        queue.append((neighbor, depth + 1))
            relevant = [edge for edge in relations.values() if edge["source"] in selected and edge["target"] in selected][:max_edges]
            for relation in relevant:
                relation["provenance"] = sorted(relation["provenance"], key=lambda proof: proof["chunk_id"] not in chunk_ids)[:3]
            return {"nodes": list(selected.values()), "edges": relevant, "limitations": []}


if __name__ == "__main__":
    index = load_index_config()
    prepared = prepare_chunks(index.knowledge_base_path, rules_path=index.applicability_rules_path)
    if prepared.errors:
        raise SystemExit("Graph build blocked by source ingestion errors.")
    print(json.dumps(build_knowledge_graph(prepared.chunks, graph_path(), source_snapshot=_snapshot(index))))
