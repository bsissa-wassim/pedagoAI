"""Split parsed documents along semantic boundaries, preserving provenance."""

import hashlib
import json
from collections.abc import Iterable, Mapping
from typing import Any

from backend.rag.models import (
    Chunk, ChunkingResult, IngestionError, LoadedDocument,
)

_COLLECTIONS = {
    "learning_units": "unit",
    "objectives": "learning_objective",
    "concepts": "concept",
    "strategies": "strategy",
    "methods": "method",
    "examples": "example",
    "agent_rules": "pedagogical_rule",
    "pedagogical_guidelines": "pedagogical_rule",
    "decision_rules": "pedagogical_rule",
    "assessment": "assessment",
    "criteria": "assessment_criterion",
    "assessment_criteria": "assessment_criterion",
}
_CRITERION_FIELDS = {
    "official_criterion_ar", "success_criterion_ar", "common_success_criterion_ar",
}
_CONTEXT_FIELDS = (
    "id", "title", "title_ar", "title_fr", "label", "label_ar", "label_fr",
    "description", "description_ar", "scope", "country", "subject", "grade",
    "language", "domain_competency", "terminal_competency",
    "competency_component", "area", "expected_performance", "provenance",
    "provenance_note_fr", "provenance_notes", "scope_note",
)


def _json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def _string(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None


def _integer(value: Any) -> int | None:
    return value if type(value) is int else None


def _title(value: Any) -> str | None:
    if isinstance(value, str):
        return _string(value)
    if not isinstance(value, dict):
        return None
    for key in ("title", "title_ar", "label", "label_ar", "description", "description_ar",
                "criterion", "official_criterion_ar", "rule_ar", "title_fr", "label_fr", "id"):
        candidate = value.get(key)
        if isinstance(candidate, dict):
            candidate = candidate.get("ar") or candidate.get("fr")
        if _string(candidate):
            return candidate
    return None


def _source_type(data: Mapping[str, Any]) -> str | None:
    if "learning_units" in data:
        return "official_curriculum"
    identifiers = {
        "PEDAGOGY_BLOOM_REVISED_COGNITIVE": "bloom_taxonomy",
        "PEDAGOGY_COMPETENCY_BASED": "competency_based",
        "PEDAGOGY_DIFFERENTIATED_LEARNING": "differentiated_learning",
        "PEDAGOGY_ACTIVE_LEARNING": "active_learning",
        "PEDAGOGY_FORMATIVE_ASSESSMENT": "formative_assessment",
    }
    return identifiers.get(data.get("id"))


def _kind(key: str, source_type: str | None, parent_type: str) -> str | None:
    if key == "levels" and source_type == "bloom_taxonomy" and parent_type == "document":
        return "cognitive_level"
    if key in _CRITERION_FIELDS and parent_type != "assessment_criterion":
        return "assessment_criterion"
    return _COLLECTIONS.get(key)


def _pages(data: Mapping[str, Any], kind: str) -> tuple[int | None, int | None]:
    """Use only explicit references, never infer a page from a document default."""
    source = data.get("source")
    source = source if isinstance(source, dict) else {}
    prefix = "criterion_" if kind == "assessment_criterion" else "objective_"
    return tuple(
        _integer(data.get(key)) if _integer(data.get(key)) is not None else
        _integer(source.get(key)) if _integer(source.get(key)) is not None else
        _integer(data.get(prefix + key))
        for key in ("pdf_page", "printed_page")
    )


def chunk_document(document: LoadedDocument) -> list[Chunk]:
    """Return deterministic chunks; input data is never mutated."""
    root = document.data
    if not isinstance(root, dict):
        raise ValueError("Document root must be an object.")
    source_type = _source_type(root)
    if source_type is None:
        raise ValueError("Unsupported TOON document structure or identifier.")
    scope = root.get("scope", {})
    if not isinstance(scope, dict):
        raise ValueError("Document scope must be an object.")
    grades = scope.get("grades")
    grade = root.get("grade", scope.get("grade"))
    if grade is None and isinstance(grades, list) and len(grades) == 1:
        grade = grades[0]
    language = root.get("language", scope.get("language", scope.get("pedagogical_language")))
    chunks: list[Chunk] = []
    seen: set[str] = set()

    def emit(
        node: Any, kind: str, section: str,
        parents: list[dict[str, Any]], inherited: dict[str, Any],
    ) -> None:
        mapping = node if isinstance(node, dict) else {}
        metadata = dict(inherited)
        if _string(mapping.get("subject")):
            metadata["subject"] = mapping["subject"]
        if kind == "unit":
            metadata["unit_id"] = _string(mapping.get("id"))
        elif _string(mapping.get("curriculum_unit_id")):
            metadata["unit_id"] = mapping["curriculum_unit_id"]
        if _integer(mapping.get("grade")) is not None:
            metadata["grade"] = mapping["grade"]
        if _string(mapping.get("language")):
            metadata["language"] = mapping["language"]

        children: list[tuple[str, str, Any]] = []
        payload = dict(mapping) if isinstance(node, dict) else node
        for key, value in mapping.items():
            child_kind = _kind(key, source_type, kind)
            if child_kind is None:
                continue
            if isinstance(value, list):
                if any(not isinstance(item, (dict, str)) for item in value):
                    raise ValueError("Semantic collection must contain objects or strings: " + key)
                children.extend((key, child_kind, item) for item in value)
            elif key in _CRITERION_FIELDS and isinstance(value, str):
                children.append((key, child_kind, value))
            else:
                raise ValueError("Expected a semantic collection: " + key)
            # Objectives retain all associated contents and nested evidence.
            if kind != "learning_objective":
                payload.pop(key, None)

        pdf_page, printed_page = _pages(mapping, kind)
        # A criterion's page belongs to the criterion, not its example's objective.
        if kind == "assessment_criterion" and not any((pdf_page, printed_page)) and parents:
            reference = parents[-1].get("criterion_source", {})
            pdf_page, printed_page = _pages(reference, kind)
        content = _json({"context": {"parents": parents, "section": section}, "data": payload})
        identity = _json({
            "document_id": root.get("id"), "source_path": document.source_path,
            "chunk_type": kind, "metadata": metadata, "content": content,
            "pdf_page": pdf_page, "printed_page": printed_page,
        })
        chunk_id = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        if chunk_id in seen:
            return
        seen.add(chunk_id)
        chunk = Chunk(
            chunk_id=chunk_id, document_id=_string(root.get("id")),
            source_type=source_type, subject=metadata["subject"],
            grade=metadata["grade"], language=metadata["language"],
            unit_id=metadata["unit_id"], chunk_type=kind, title=_title(node),
            content=content, source_path=document.source_path,
            pdf_page=pdf_page, printed_page=printed_page,
        )
        chunks.append(chunk)
        parent = {"chunk_id": chunk_id, "chunk_type": kind,
                  "context": {key: mapping[key] for key in _CONTEXT_FIELDS if key in mapping}
                  if kind == "document" else payload}
        if any(key in mapping for key in ("criterion_pdf_page", "criterion_printed_page",
                                           "assessment_pdf_page", "assessment_printed_page")):
            parent["criterion_source"] = {
                "pdf_page": mapping.get("criterion_pdf_page", mapping.get("assessment_pdf_page")),
                "printed_page": mapping.get("criterion_printed_page", mapping.get("assessment_printed_page")),
            }
        if kind == "assessment" and isinstance(mapping.get("source"), dict):
            parent["criterion_source"] = mapping["source"]
        for key, child_kind, child in children:
            emit(child, child_kind, key, parents + [parent], metadata)

    emit(root, "document", "document", [], {
        "subject": _string(root.get("subject", scope.get("subject"))),
        "grade": _integer(grade), "language": _string(language), "unit_id": None,
    })
    return chunks


def chunk_documents(documents: Iterable[LoadedDocument]) -> ChunkingResult:
    """Isolate document failures and remove exact duplicates across the batch."""
    result = ChunkingResult()
    seen: set[str] = set()
    for document in documents:
        try:
            chunks = chunk_document(document)
        except (TypeError, ValueError, KeyError, RecursionError) as error:
            result.errors.append(IngestionError(document.source_path, "chunking", str(error)))
            continue
        for chunk in chunks:
            if chunk.chunk_id not in seen:
                seen.add(chunk.chunk_id)
                result.chunks.append(chunk)
    return result
