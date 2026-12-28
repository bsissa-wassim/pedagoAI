"""Deterministic workflow boundaries; final export requires teacher approval."""

import hashlib
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError
from langgraph.types import interrupt

from schemas.common import JsonObject
from schemas.request import SessionRequest
from schemas.state import TeacherDecision, WorkflowState


def initialize_request(payload: JsonObject) -> WorkflowState:
    try:
        request = SessionRequest.model_validate(payload)
    except ValidationError as error:
        return {
            "request": None,
            "revision_context": {
                "previous_issues": [
                    {"code": "invalid_request", "fields": [
                        {"field": ".".join(str(part) for part in item["loc"]), "message": item["msg"]}
                        for item in error.errors()
                    ]},
                ],
            },
        }
    return {
        "request": request.model_dump(mode="json"),
        "revision_context": {"automatic_revision_round": 0},
    }


def join_outputs(state: WorkflowState) -> WorkflowState:
    """Require both branches to be present or explicitly failed."""
    visual = state.get("visual_assets")
    assessment = state.get("assessment")
    issues: list[JsonObject] = []
    if visual is None:
        issues.append({"code": "missing_visual_output", "severity": "warning"})
    elif isinstance(visual, dict) and visual.get("status") == "blocked":
        issues.append({"code": "visual_blocked", "severity": "warning"})
    if assessment is None:
        issues.append({"code": "missing_assessment_output", "severity": "blocking"})
    if assessment is not None and isinstance(assessment, dict) and assessment.get("status") not in {"success", "needs_revision"}:
        issues.append({"code": "assessment_unusable", "severity": "blocking"})
    context = dict(state.get("revision_context") or {})
    if issues:
        context["previous_issues"] = issues
    return {"revision_context": context}


def teacher_review(state: WorkflowState) -> WorkflowState:
    decision = state.get("teacher_decision")
    if decision is not None:
        return {}
    response = interrupt({
        "status": "teacher_review_required",
        "message": "Review the draft and return approve, regenerate or cancel.",
        "actions": ["approve", "regenerate", "cancel"],
    })
    if not isinstance(response, dict) or response.get("action") not in {"approve", "regenerate", "cancel"}:
        return {"teacher_decision": {"action": "cancel"}}
    result: TeacherDecision = {"action": response["action"]}
    if response.get("selected_targets"):
        result["selected_targets"] = response["selected_targets"]
    if response.get("feedback"):
        result["feedback"] = response["feedback"]
    return {"teacher_decision": result}


def assemble_export(state: WorkflowState) -> WorkflowState:
    decision = state.get("teacher_decision")
    validation = state.get("validation_report")
    if not decision or decision.get("action") != "approve":
        return {"final_artifact": {"status": "not_approved"}}
    if (not isinstance(validation, dict) or validation.get("status") != "ready_for_review"
            or any(issue.get("severity") == "blocking" for issue in validation.get("issues", []))):
        return {"final_artifact": {"status": "blocked"}}
    artifact = {
        "status": "ready",
        "request": state.get("request"),
        "knowledge": state.get("knowledge"),
        "pedagogical_plan": state.get("pedagogical_plan"),
        "lesson_content": state.get("lesson_content"),
        "visual_assets": state.get("visual_assets"),
        "assessment": state.get("assessment"),
        "validation_report": validation,
    }
    encoded = json.dumps(artifact, ensure_ascii=False, sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(encoded).hexdigest()[:20]
    root = Path(__file__).resolve().parents[1] / "output" / "approved"
    root.mkdir(parents=True, exist_ok=True)
    artifact_path = root / ("pedagoai_" + digest + ".json")
    artifact_path.write_text(json.dumps(artifact, ensure_ascii=False, indent=2), encoding="utf-8")
    artifact["artifact_path"] = artifact_path.as_posix()
    return {"final_artifact": artifact}


def assemble_lesson(state: WorkflowState) -> WorkflowState:
    """Assemble a reviewable lesson without impersonating teacher approval."""
    keys = ("request", "knowledge", "pedagogical_plan", "lesson_content", "visual_assets", "assessment", "validation_report")
    report = state.get("validation_report") or {}
    lesson = {key: state.get(key) for key in keys}
    lesson.update(status=report.get("status", "incomplete"), teacher_approval="pending",
                  agent_errors=state.get("agent_errors") or {})
    return {"lesson": lesson}
