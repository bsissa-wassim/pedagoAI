"""Validated, sourced Knowledge Agent results and tool traces."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class DocumentaryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: str
    content: str
    source_path: str
    source_type: str
    metadata: dict[str, Any]
    distance: float | None = None
    score: float | None = None
    source_ref: dict[str, Any]
    printed_page: int | None = None
    relevance_note: str | None = None


class ToolTrace(BaseModel):
    tool: str
    arguments: dict[str, Any]
    status: str
    chunk_ids: list[str] = Field(default_factory=list)
    error: str | None = None


class KnowledgeAgentOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["success", "needs_clarification", "insufficient_evidence", "error"]
    curriculum_id: str | None = None
    matched_units: list[DocumentaryResult] = Field(default_factory=list)
    official_objectives: list[DocumentaryResult] = Field(default_factory=list)
    competency_components: list[DocumentaryResult] = Field(default_factory=list)
    learning_contents: list[DocumentaryResult] = Field(default_factory=list)
    prerequisites: list[DocumentaryResult] = Field(default_factory=list)
    assessment_criteria: list[DocumentaryResult] = Field(default_factory=list)
    bloom_candidates: list[DocumentaryResult] = Field(default_factory=list)
    pedagogical_references: list[DocumentaryResult] = Field(default_factory=list)
    differentiation_strategies: list[DocumentaryResult] = Field(default_factory=list)
    active_learning_strategies: list[DocumentaryResult] = Field(default_factory=list)
    formative_assessment_methods: list[DocumentaryResult] = Field(default_factory=list)
    concept_nodes: list[dict[str, Any]] = Field(default_factory=list)
    concept_edges: list[dict[str, Any]] = Field(default_factory=list)
    source_evidence: list[DocumentaryResult] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    tool_traces: list[ToolTrace] = Field(default_factory=list)
