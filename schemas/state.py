"""Shared state keys declared by the external registry."""

from typing_extensions import NotRequired, TypedDict, Annotated

from schemas.common import AgentId, JsonObject
from schemas.request import LessonRequest


class RevisionContext(TypedDict, total=False):
    targets: list[AgentId]
    previous_issues: list[JsonObject]
    invalidated_keys: list[str]
    automatic_revision_round: int


class TeacherDecision(TypedDict):
    action: str
    selected_targets: NotRequired[list[AgentId]]
    feedback: NotRequired[str]


class AgentFailure(TypedDict):
    agent_id: str
    error_type: str
    message: str


def merge_errors(previous: dict, update: dict) -> dict:
    return {key: value for key, value in {**previous, **update}.items() if value is not None}


class WorkflowState(TypedDict, total=False):
    request: LessonRequest | None
    knowledge: JsonObject | None
    pedagogical_plan: JsonObject | None
    lesson_content: JsonObject | None
    visual_assets: JsonObject | None
    assessment: JsonObject | None
    validation_report: JsonObject | None
    revision_context: RevisionContext
    teacher_decision: TeacherDecision | None
    final_artifact: JsonObject | None
    lesson: JsonObject | None
    agent_errors: Annotated[dict[str, AgentFailure | None], merge_errors]
