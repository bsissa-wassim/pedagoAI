"""Deterministic pedagogical applicability enrichment without model inference."""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from typing_extensions import TypedDict

from backend.rag.loaders import parse_toon
from backend.rag.models import Chunk, IngestionError

DEFAULT_RULES_PATH = Path(__file__).resolve().parents[2] / "config" / "pedagogy_applicability.toon"
Origin = Literal["extracted", "rule_based", "annotated"]
Status = Literal["verified", "proposed", "unknown"]


class PedagogyMetadata(TypedDict):
    pedagogy_category: str
    concept_id: str | None
    strategy_id: str | None
    method_id: str | None
    chunk_type: str
    applicable_grades: list[int] | None
    applicable_subjects: list[str] | None
    bloom_candidates: list[str] | None
    lesson_phases: list[str] | None
    learning_objective_types: list[str] | None
    class_profiles: list[str] | None
    organization: list[str] | None
    required_resources: list[str] | None
    optional_resources: list[str] | None
    suggested_duration_minutes: int | None
    prerequisites: list[str] | None
    applicability_conditions: list[str] | None
    limitations: list[str] | None
    metadata_origin: Origin
    source_ref: dict[str, Any]
    annotation_status: Status
    field_provenance: dict[str, dict[str, Any]]
    applicability_policy: dict[str, Any]


APPLICABILITY_FIELDS = (
    "applicable_grades", "applicable_subjects", "bloom_candidates", "lesson_phases",
    "learning_objective_types", "class_profiles", "organization", "required_resources",
    "optional_resources", "suggested_duration_minutes", "prerequisites",
    "applicability_conditions", "limitations",
)


@dataclass(frozen=True)
class EnrichedChunk:
    chunk: Chunk
    metadata: PedagogyMetadata | None


@dataclass
class EnrichmentResult:
    chunks: list[EnrichedChunk] = field(default_factory=list)
    errors: list[IngestionError] = field(default_factory=list)


def load_rules(path: str | Path = DEFAULT_RULES_PATH) -> dict[str, Any]:
    rules = parse_toon(Path(path).read_text(encoding="utf-8-sig"))
    for key in ("policy", "vocabulary", "extraction_fields", "identity_fields",
                "organization_map", "phase_map", "bloom_map", "annotations"):
        if not isinstance(rules.get(key), dict):
            raise ValueError("Missing or invalid applicability configuration: " + key)
    if not isinstance(rules.get("categories"), list):
        raise ValueError("Applicability categories must be a list.")
    for identifier, annotation in rules["annotations"].items():
        if not isinstance(annotation, dict):
            raise ValueError("Invalid annotation: " + identifier)
        for key, values in annotation.items():
            if key not in APPLICABILITY_FIELDS or not isinstance(values, list) or not values:
                raise ValueError("Invalid annotation field: " + identifier + "." + key)
            vocabulary = rules["vocabulary"].get(key)
            if vocabulary and any(value not in vocabulary for value in values):
                raise ValueError("Unknown annotation vocabulary: " + identifier + "." + key)
    return rules


def _values(value: Any) -> list[Any] | None:
    values = value if isinstance(value, list) else [value]
    return list(dict.fromkeys(values)) if values and all(isinstance(v, (str, int)) and not isinstance(v, bool) for v in values) else None


def enrich_chunk(chunk: Chunk, rules: dict[str, Any], *, rules_path: str) -> EnrichedChunk:
    if chunk.source_type not in rules["categories"]:
        return EnrichedChunk(chunk, None)
    content = json.loads(chunk.content)
    node = content["data"]
    records = [("data", node)] if isinstance(node, dict) else []
    records.extend(
        ("context.parents." + str(index) + ".context", parent["context"])
        for index, parent in reversed(list(enumerate(content["context"]["parents"])))
        if isinstance(parent.get("context"), dict)
    )
    provenance: dict[str, dict[str, Any]] = {}
    result: dict[str, Any] = {key: None for key in APPLICABILITY_FIELDS}
    result.update(concept_id=None, strategy_id=None, method_id=None)

    def put(key: str, value: Any, origin: Origin, location: str, evidence: Any) -> None:
        if value is None:
            return
        result[key] = value
        provenance[key] = {
            "metadata_origin": origin,
            "annotation_status": "verified" if origin == "extracted" else "proposed",
            "source_ref": {"source_path": rules_path if origin == "annotated" else chunk.source_path,
                           "field": location},
            "evidence": evidence,
        }
        if origin == "rule_based":
            provenance[key]["rule_ref"] = rules_path

    def find(names: list[str]) -> tuple[Any, str]:
        for location, record in records:
            for name in names:
                if record.get(name) is not None:
                    return record[name], location + "." + name
        return None, ""

    for location, record in records:
        scope = record.get("scope")
        if isinstance(scope, dict):
            grades = scope.get("grades", scope.get("grade"))
            subjects = scope.get("subjects", scope.get("subject"))
            put("applicable_grades", _values(grades), "extracted", location + ".scope", grades)
            put("applicable_subjects", _values(subjects), "extracted", location + ".scope", subjects)
            break
    if chunk.grade is not None:
        put("applicable_grades", [chunk.grade], "extracted", "chunk.grade", chunk.grade)
    if chunk.subject is not None:
        put("applicable_subjects", [chunk.subject], "extracted", "chunk.subject", chunk.subject)

    for key, source_field in rules["identity_fields"].get(chunk.chunk_type, {}).items():
        if isinstance(node, dict) and isinstance(node.get(source_field), str):
            put(key, node[source_field], "extracted", "data." + source_field, node[source_field])
    for key in ("concept_id", "strategy_id", "method_id"):
        if result[key] is None:
            value, location = find([key])
            if isinstance(value, str):
                put(key, value, "extracted", location, value)
    if result["strategy_id"] is None:
        values, location = find(["strategy_ids"])
        if isinstance(values, list) and len(values) == 1 and isinstance(values[0], str):
            put("strategy_id", values[0], "extracted", location, values)

    for key, names in rules["extraction_fields"].items():
        raw, location = find(names)
        if raw is None:
            continue
        value = _values(raw)
        origin: Origin = "extracted"
        if key == "suggested_duration_minutes":
            value = raw if type(raw) is int and raw > 0 else None
        elif key == "bloom_candidates":
            mapped = [rules["bloom_map"].get(item) for item in value or []]
            value = mapped if mapped and all(mapped) else None
            origin = "rule_based"
        elif key == "organization":
            value = rules["organization_map"].get(raw) if isinstance(raw, str) else None
            origin = "rule_based"
        elif key == "lesson_phases":
            mapped = [rules["phase_map"].get(item) for item in value or []]
            value = list(dict.fromkeys(v for group in mapped for v in group)) if mapped and all(mapped) else None
            origin = "rule_based"
        put(key, value, origin, location, raw)

    if result["bloom_candidates"] is None:
        for location, record in records:
            value = rules["bloom_map"].get(record.get("id"))
            if value:
                put("bloom_candidates", [value], "rule_based", location + ".id", record["id"])
                break

    # Apply only annotations belonging to the chunk's own entity. A general
    # strategy must never inherit restrictions from one of its examples.
    identifier = node.get("id") if isinstance(node, dict) else None
    for key, values in rules["annotations"].get(identifier, {}).items():
        if result[key] is None:
            put(key, values, "annotated", "annotations." + identifier + "." + key, values)

    for key in (*APPLICABILITY_FIELDS, "concept_id", "strategy_id", "method_id"):
        if key not in provenance:
            provenance[key] = {"metadata_origin": None, "annotation_status": "unknown",
                               "source_ref": None, "evidence": None}
    origins = {item["metadata_origin"] for item in provenance.values()}
    origin = "annotated" if "annotated" in origins else "rule_based" if "rule_based" in origins else "extracted"
    result.update(
        pedagogy_category=chunk.source_type, chunk_type=chunk.chunk_type,
        metadata_origin=origin,
        annotation_status="proposed" if origin != "extracted" else "verified",
        source_ref={"source_path": chunk.source_path, "document_id": chunk.document_id,
                    "chunk_id": chunk.chunk_id, "section": content["context"]["section"],
                    "pdf_page": chunk.pdf_page, "printed_page": chunk.printed_page},
        field_provenance=provenance,
        applicability_policy=rules["policy"],
    )
    return EnrichedChunk(chunk, result)


def enrich_chunks(
    chunks: Iterable[Chunk], *, rules_path: str | Path = DEFAULT_RULES_PATH,
) -> EnrichmentResult:
    result = EnrichmentResult()
    try:
        rules = load_rules(rules_path)
    except (OSError, TypeError, ValueError) as error:
        result.errors.append(IngestionError(str(rules_path), "metadata_configuration", str(error)))
        return result
    for chunk in chunks:
        try:
            result.chunks.append(enrich_chunk(chunk, rules, rules_path=str(rules_path)))
        except (KeyError, TypeError, ValueError) as error:
            result.errors.append(IngestionError(chunk.source_path, "metadata_enrichment", str(error)))
    return result


def to_chroma_metadata(record: EnrichedChunk, *, serialize_lists: bool = True) -> dict[str, Any]:
    """Prepare metadata without importing Chroma or assuming its installed version.

    Defaults to scalar-only values. Opt out only for clients supporting primitive
    arrays. Manifests retain the types of serialized values and omitted nulls.
    """
    logical = asdict(record.chunk)
    logical.pop("content")
    logical.update(record.metadata or {})
    output: dict[str, Any] = {}
    encoded: list[str] = []
    nulls: list[str] = []
    for key, value in logical.items():
        if value is None:
            nulls.append(key)
        elif isinstance(value, dict) or isinstance(value, list) and (
            serialize_lists or not value or any(type(item) not in (str, int, float, bool) for item in value)
        ):
            output[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
            encoded.append(key)
        else:
            output[key] = value
    output["__json_fields"] = json.dumps(encoded)
    output["__null_fields"] = json.dumps(nulls)
    return output


def from_chroma_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    """Recover structured lists, objects and unknown values from the adapter."""
    logical = dict(metadata)
    encoded = json.loads(logical.pop("__json_fields", "[]"))
    nulls = json.loads(logical.pop("__null_fields", "[]"))
    for key in encoded:
        logical[key] = json.loads(logical[key])
    for key in nulls:
        logical[key] = None
    return logical
