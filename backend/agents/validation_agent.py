"""Deterministic validation across the sourced lesson package."""

from typing import Any
from decimal import Decimal, InvalidOperation

from schemas.generation import (
    AssessmentOutput, ContentOutput, PedagogyOutput, ValidationIssue, ValidationOutput,
    VisualOutput,
)
from schemas.knowledge import KnowledgeAgentOutput
from schemas.request import SessionRequest
from backend.services.assets import AssetService


class ValidationAgent:
    def run(self, state: dict[str, Any]) -> ValidationOutput:
        request = SessionRequest.model_validate(state["request"])
        knowledge = KnowledgeAgentOutput.model_validate(state["knowledge"])
        plan = PedagogyOutput.model_validate(state["pedagogical_plan"])
        content = ContentOutput.model_validate(state["lesson_content"])
        assessment = AssessmentOutput.model_validate(state["assessment"])
        visual = VisualOutput.model_validate(state["visual_assets"]) if state.get("visual_assets") else VisualOutput(status="blocked")
        issues: list[ValidationIssue] = []
        checks: list[dict[str, Any]] = []

        def defect(code, agent, section, evidence, correction):
            issues.append(ValidationIssue(code=code, severity="blocking", affected_agent=agent,
                affected_section=section, evidence=evidence, correction_suggestion=correction))

        for agent, sections in {
            "pedagogy_agent": {"learning_objectives": plan.learning_objectives, "lesson_phases": plan.lesson_phases,
                               "teaching_approaches": plan.teaching_approaches},
            "content_agent": {"sections": content.sections, "worked_examples": content.worked_examples,
                              "guided_practice": content.guided_practice, "key_takeaways": content.key_takeaways},
            "assessment_agent": {"differentiated_activities": assessment.differentiated_activities,
                                 "formative_assessments": assessment.formative_assessments, "answer_keys": assessment.answer_keys},
        }.items():
            for name, values in sections.items():
                if not values:
                    defect("empty_required_section", agent, name, {}, "Generate the required nonempty section.")
        known_sources = {item.chunk_id for item in knowledge.source_evidence}
        for agent, output in [("pedagogy_agent", plan), ("content_agent", content), ("assessment_agent", assessment)]:
            if output.status != "success":
                defect("agent_unusable", agent, "status", {"status": output.status}, "Return a complete successful output or report the missing evidence.")
            for source_id in output.source_refs:
                if source_id not in known_sources:
                    defect("unknown_source_reference", agent, "source_refs", {"source_id": source_id}, "Use only IDs from verified knowledge evidence.")
        if assessment.observation_grid.get("rows"):
            defect("invented_observations", "assessment_agent", "observation_grid", {}, "Leave observation rows empty until a teacher supplies observations.")

        duration = sum(phase.duration_minutes for phase in plan.lesson_phases)
        checks.append({"code": "phase_duration", "passed": duration == request.duration_minutes,
                       "expected": request.duration_minutes, "actual": duration})
        if duration != request.duration_minutes:
            issues.append(ValidationIssue(
                code="duration_mismatch", severity="blocking", affected_agent="pedagogy_agent",
                affected_section="lesson_phases",
                evidence={"expected": request.duration_minutes, "actual": duration},
                correction_suggestion="Adjust phase durations to equal the requested total exactly.",
            ))

        objective_ids = {item.objective_id for item in plan.learning_objectives}
        phase_ids = {item.phase_id for item in plan.lesson_phases}
        if len(objective_ids) != len(plan.learning_objectives) or len(phase_ids) != len(plan.lesson_phases):
            defect("duplicate_plan_identifier", "pedagogy_agent", "identifiers", {}, "Assign unique objective and phase IDs.")
        for phase in plan.lesson_phases:
            if not phase.objective_ids or any(identifier not in objective_ids for identifier in phase.objective_ids):
                defect("phase_objective_missing", "pedagogy_agent", phase.phase_id, {}, "Reference an existing lesson objective.")
        all_activities = assessment.differentiated_activities + assessment.formative_assessments
        answers = {item.activity_id: item for item in assessment.answer_keys}
        if len(answers) != len(assessment.answer_keys):
            defect("duplicate_answer_key", "assessment_agent", "answer_keys", {}, "Return exactly one key for each activity ID.")
        activity_definitions = {}
        for activity in all_activities:
            definition = activity.model_dump(mode="json")
            if activity.activity_id in activity_definitions and activity_definitions[activity.activity_id] != definition:
                defect("duplicate_activity_identifier", "assessment_agent", "activities", {}, "Use different IDs for different tasks; identical task references may be reused across views.")
            activity_definitions[activity.activity_id] = definition
        for activity in all_activities:
            if activity.activity_id not in answers:
                defect("missing_answer_key", "assessment_agent", activity.activity_id, {}, "Provide a matching answer key.")
            problem = activity.problem
            operands = problem.get("operands", [])
            if problem.get("operation") == "addition" and operands and all(type(value) in (int, float) for value in operands):
                key = answers.get(activity.activity_id)
                correct = False
                if key is not None:
                    try:
                        correct = Decimal(str(key.expected_answer).strip()) == sum(Decimal(str(n)) for n in operands)
                    except (InvalidOperation, ValueError):
                        pass
                    checks.append({"code": "arithmetic_key", "activity_id": activity.activity_id, "passed": correct})
                if key is not None and not correct:
                    defect("incorrect_arithmetic_key", "assessment_agent", activity.activity_id,
                           {"operands": operands, "expected_answer": key.expected_answer, "computed": sum(operands)}, "Correct the numeric key using the operands.")
            phase = next((p for p in plan.lesson_phases if p.phase_id == activity.phase_id), None)
            if phase and activity.duration_minutes > phase.duration_minutes:
                defect("activity_exceeds_phase", "assessment_agent", activity.activity_id, {}, "Fit the activity within its existing phase duration.")
            if activity.objective_id not in objective_ids:
                issues.append(ValidationIssue(code="activity_objective_missing", severity="blocking",
                                              affected_agent="assessment_agent", affected_section=activity.activity_id,
                                              evidence={"objective_id": activity.objective_id},
                                              correction_suggestion="Reference an objective declared in the pedagogical plan."))
            if activity.phase_id not in phase_ids:
                issues.append(ValidationIssue(code="activity_phase_missing", severity="blocking",
                                              affected_agent="assessment_agent", affected_section=activity.activity_id,
                                              evidence={"phase_id": activity.phase_id},
                                              correction_suggestion="Reference an existing lesson phase."))

        for section in content.sections:
            if not section.objective_ids:
                defect("content_objective_missing", "content_agent", section.section_id, {}, "Reference at least one lesson objective.")
            if section.phase_id not in phase_ids:
                issues.append(ValidationIssue(code="content_phase_missing", severity="blocking",
                                              affected_agent="content_agent", affected_section=section.section_id,
                                              evidence={"phase_id": section.phase_id},
                                              correction_suggestion="Reference an existing lesson phase."))
            if any(objective_id not in objective_ids for objective_id in section.objective_ids):
                issues.append(ValidationIssue(code="content_objective_missing", severity="blocking",
                                              affected_agent="content_agent", affected_section=section.section_id,
                                              evidence={"objective_ids": section.objective_ids},
                                              correction_suggestion="Reference objectives declared in the pedagogical plan."))

        requested_ids = {item.visual_id for item in content.visual_requests}
        generated_ids = {item.visual_id for item in visual.diagrams}
        if visual.concept_graph:
            generated_ids.add(visual.concept_graph.visual_id)
        missing_required = list({item.visual_id for item in content.visual_requests
                                 if item.required and item.visual_id not in generated_ids} | {
            item["visual_id"] for item in visual.unavailable_assets + visual.asset_errors
            if item.get("required")
        })
        missing_optional = [item for item in visual.unavailable_assets + visual.asset_errors if not item.get("required")]
        media = visual.diagrams + ([visual.concept_graph] if visual.concept_graph else [])
        for asset in media:
            try:
                AssetService().get_asset(asset.asset_id)
            except (OSError, ValueError, KeyError):
                defect("asset_integrity_failed", "visual_agent", asset.visual_id, {}, "Provide a persisted asset with verified bytes and metadata.")
            if asset.objective_id not in objective_ids:
                defect("visual_objective_missing", "visual_agent", asset.visual_id, {}, "Reference an existing lesson objective.")
        checks.append({"code": "visual_requests", "passed": not missing_required,
                       "requested": sorted(requested_ids), "generated": sorted(generated_ids)})
        for visual_id in missing_required:
            issues.append(ValidationIssue(code="required_visual_unavailable", severity="blocking",
                                          affected_agent="visual_agent", affected_section=visual_id,
                                          evidence={"visual_id": visual_id},
                                          correction_suggestion="Provide a verified substitute or remove the optional designation."))
        if (request.visual_preferences or {}).get("required") and not media:
            defect("requested_visual_missing", "visual_agent", "visual_assets", {}, "Render the visualization required by the teacher.")
        if (request.visual_preferences or {}).get("mermaid") and not any(asset.source.get("kind") == "mcp_mermaid" for asset in media):
            defect("requested_mermaid_missing", "visual_agent", "visual_assets", {}, "Use the real Mermaid MCP renderer requested by the teacher.")
        for item in missing_optional:
            issues.append(ValidationIssue(code="optional_visual_unavailable", severity="warning",
                                          affected_agent="visual_agent", affected_section=item["visual_id"],
                                          evidence=item,
                                          correction_suggestion="Use a text-only substitute and retain the limitation."))

        official_ids = {item.chunk_id for item in knowledge.official_objectives}
        unchecked_objectives = [
            item.objective_id for item in plan.learning_objectives
            if item.official_chunk_id not in official_ids
        ]
        if unchecked_objectives:
            issues.append(ValidationIssue(code="unverified_objective", severity="blocking",
                                          affected_agent="pedagogy_agent", affected_section="learning_objectives",
                                          evidence={"objective_ids": unchecked_objectives},
                                          correction_suggestion="Regenerate objectives from verified official evidence."))

        blocking = [item for item in issues if item.severity == "blocking"]
        revision_targets = list(dict.fromkeys(
            item.affected_agent for item in blocking
        ))
        status = ("blocked" if missing_required else "needs_revision") if blocking else "ready_for_review"
        summary = "Aucun problème bloquant." if not blocking else "Des problèmes bloquants nécessitent une correction."
        if not blocking and issues:
            summary = "Avertissements à examiner avant approbation."
        return ValidationOutput(
            status=status, checks=checks, issues=issues,
            source_trace=[{"chunk_id": item.chunk_id, "source_path": item.source_path}
                          for item in knowledge.source_evidence],
            revision_targets=revision_targets,
            teacher_review_required=True,
            summary_fr=summary,
        )
