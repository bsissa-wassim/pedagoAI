"""Conditional routing and dependency invalidation boundaries."""

from typing import Iterable

from schemas.common import AgentId, JsonObject
from schemas.state import WorkflowState


INVALIDATION: dict[AgentId, tuple[str, ...]] = {
    "knowledge_agent": ("knowledge", "pedagogical_plan", "lesson_content", "visual_assets", "assessment", "validation_report"),
    "pedagogy_agent": ("pedagogical_plan", "lesson_content", "visual_assets", "assessment", "validation_report"),
    "content_agent": ("lesson_content", "visual_assets", "assessment", "validation_report"),
    "visual_agent": ("visual_assets", "validation_report"),
    "assessment_agent": ("assessment", "validation_report"),
}


def route_next(state: WorkflowState, registry: JsonObject) -> str:
    if "request" not in state:
        return "teacher_review"
    knowledge = state.get("knowledge")
    if isinstance(knowledge, dict) and knowledge.get("status") in {"needs_clarification", "insufficient_evidence", "error"}:
        return "teacher_review"
    plan = state.get("pedagogical_plan")
    if isinstance(plan, dict) and plan.get("status") in {"needs_revision", "blocked"}:
        return "teacher_review"
    validation = state.get("validation_report")
    if isinstance(validation, dict):
        status = validation.get("status")
        context = state.get("revision_context") or {}
        round_number = int(context.get("automatic_revision_round", 0))
        from backend.services.settings import runtime_config
        maximum = runtime_config()["limits"]["max_automatic_revision_rounds"]
        if status == "needs_revision" and round_number < maximum:
            return "revision_router"
        if status in {"needs_revision", "blocked"}:
            return "teacher_review"
    decision = state.get("teacher_decision")
    if isinstance(decision, dict):
        action = decision.get("action")
        if action == "regenerate":
            return "revision_router"
        if action == "cancel":
            return "end"
    return "teacher_review"


def revision_router(state: WorkflowState, registry: JsonObject) -> WorkflowState:
    """Invalidate the earliest upstream target and its dependent outputs."""
    report = state.get("validation_report")
    targets: Iterable[AgentId] = ()
    if isinstance(report, dict):
        targets = tuple(report.get("revision_targets") or ())
    decision = state.get("teacher_decision")
    if isinstance(decision, dict) and decision.get("action") == "regenerate":
        selected = decision.get("selected_targets") or ()
        if selected:
            targets = tuple(selected)
    priority: dict[AgentId, int] = {
        "knowledge_agent": 0, "pedagogy_agent": 1, "content_agent": 2,
        "visual_agent": 3, "assessment_agent": 4,
    }
    valid_targets = [target for target in targets if target in INVALIDATION]
    if not valid_targets:
        valid_targets = ["pedagogy_agent"]
    target = min(valid_targets, key=lambda item: priority[item])
    # LangGraph merges node updates; omitting a key does not delete its old value.
    result = {}
    for key in INVALIDATION[target]:
        result[key] = None
    context = dict(state.get("revision_context") or {})
    context["targets"] = [target]
    context["invalidated_keys"] = list(INVALIDATION[target])
    context["automatic_revision_round"] = 0 if decision and decision.get("action") == "regenerate" else int(context.get("automatic_revision_round", 0)) + 1
    context["previous_issues"] = list(report.get("issues", [])) if isinstance(report, dict) else []
    result["revision_context"] = context
    result["teacher_decision"] = None
    result["final_artifact"] = None
    result["lesson"] = None
    result["agent_errors"] = {name: None for name in priority if name in valid_targets or priority[name] <= 2 and priority[name] >= priority[target]}
    return result
