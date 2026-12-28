"""Structured lesson drafts, media, assessment and validation contracts."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from schemas.common import AgentId


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LearningObjective(Contract):
    objective_id: str
    description: str
    official_objective: str
    official_chunk_id: str
    bloom_candidates: list[str] = Field(default_factory=list)
    status: Literal["proposed"] = "proposed"


class LessonPhase(Contract):
    phase_id: str
    phase_type: str
    objective_ids: list[str] = Field(min_length=1)
    duration_minutes: int = Field(gt=0)
    teacher_actions: list[str]
    learner_actions: list[str]
    resources: list[str]
    expected_result: str
    formative_check: str


class PedagogyOutput(Contract):
    status: str = "success"
    generation_mode: str = "ollama"
    lesson_title: str
    terminal_competencies: list[str]
    session_competency: str
    learning_objectives: list[LearningObjective]
    prerequisites: list[str] = Field(default_factory=list)
    teaching_approaches: list[dict[str, Any]] = Field(default_factory=list)
    materials: list[str]
    lesson_phases: list[LessonPhase]
    teacher_actions: list[str]
    learner_actions: list[str]
    formative_checkpoints: list[str]
    differentiation_plan: dict[str, Any]
    source_refs: list[str]
    limitations: list[str] = Field(default_factory=list)


class LessonSection(Contract):
    section_id: str
    phase_id: str
    objective_ids: list[str]
    title: str
    explanations: list[str]
    source_refs: list[str]


class Exercise(Contract):
    activity_id: str
    objective_id: str
    phase_id: str
    variant: Literal["support", "standard", "extension"] = "standard"
    instruction: str
    problem: dict[str, Any]
    resources: list[str]
    duration_minutes: int = Field(gt=0)
    success_indicator: str
    source_refs: list[str]


class VisualRequest(Contract):
    visual_id: str
    objective_id: str
    type: Literal["diagram", "concept_graph"]
    description: str
    data: dict[str, Any] = Field(default_factory=dict)
    required: bool = False


class ContentOutput(Contract):
    status: str = "success"
    generation_mode: str = "ollama"
    student_facing_title: str
    sections: list[LessonSection]
    worked_examples: list[dict[str, Any]]
    guided_practice: list[Exercise]
    key_takeaways: list[str]
    visual_requests: list[VisualRequest]
    concept_map_spec: dict[str, Any]
    source_refs: list[str]
    limitations: list[str] = Field(default_factory=list)


class AnswerKey(Contract):
    activity_id: str
    expected_answer: Any
    explanation: str
    provenance: Literal["computed", "source_based", "teacher_review_required"]


class AssessmentOutput(Contract):
    status: str = "success"
    generation_mode: str = "ollama"
    differentiated_activities: list[Exercise]
    formative_assessments: list[Exercise]
    answer_keys: list[AnswerKey]
    success_criteria: list[dict[str, Any]]
    observation_grid: dict[str, Any]
    feedback_templates: list[str]
    remediation_activities: list[dict[str, Any]]
    transfer_activities: list[dict[str, Any]]
    source_refs: list[str]
    limitations: list[str] = Field(default_factory=list)


class VisualAsset(Contract):
    asset_id: str
    visual_id: str
    objective_id: str
    type: str
    asset_path: str
    description: str
    alt_text: str
    source: dict[str, Any]
    license: str | None = None
    validation_status: str


class VisualOutput(Contract):
    status: str = "success"
    diagrams: list[VisualAsset] = Field(default_factory=list)
    concept_graph: VisualAsset | None = None
    unavailable_assets: list[dict[str, Any]] = Field(default_factory=list)
    asset_errors: list[dict[str, Any]] = Field(default_factory=list)
    tool_traces: list[dict[str, Any]] = Field(default_factory=list)
    generation_mode: str = "ollama"
    visual_requests: list[VisualRequest] = Field(default_factory=list)


class VisualPlan(Contract):
    visual_requests: list[VisualRequest] = Field(max_length=2)
    limitations: list[str] = Field(default_factory=list)


class ValidationIssue(Contract):
    code: str
    severity: Literal["blocking", "warning"]
    affected_agent: AgentId
    affected_section: str
    evidence: dict[str, Any]
    correction_suggestion: str


class ValidationOutput(Contract):
    status: Literal["ready_for_review", "needs_revision", "blocked"]
    checks: list[dict[str, Any]]
    issues: list[ValidationIssue]
    source_trace: list[dict[str, Any]]
    revision_targets: list[AgentId]
    teacher_review_required: bool = True
    summary_fr: str


class ReviewDecision(Contract):
    action: Literal["approve", "regenerate", "cancel"]
    target: AgentId | None = None
    selected_sections: list[str] = Field(default_factory=list)
    feedback: str | None = None
    patch: dict[str, Any] | None = None
