"""Prepare aligned alternative tasks, real computed keys and an empty observation grid."""

from typing import Any

from backend.services.inputs import validated_inputs
from backend.services.generation import external_generation
from schemas.generation import AssessmentOutput, PedagogyOutput, AnswerKey


class AssessmentAgent:
    @staticmethod
    def finalize_output(output: AssessmentOutput) -> AssessmentOutput:
        """Compute arithmetic keys from actual generated tasks, with explicit provenance."""
        activities = {item.activity_id: item for item in output.differentiated_activities + output.formative_assessments}
        keys = {item.activity_id: item for item in output.answer_keys if item.activity_id in activities}
        computed = False
        for identifier, activity in activities.items():
            operands = activity.problem.get("operands", [])
            if activity.problem.get("operation") == "addition" and operands and all(type(value) is int and value >= 0 for value in operands):
                answer = sum(operands)
                keys[identifier] = AnswerKey(activity_id=identifier, expected_answer=answer,
                    explanation=" + ".join(map(str, operands)) + " = " + str(answer), provenance="computed")
                computed = True
        output.answer_keys = list(keys.values())
        if computed:
            note = "Arithmetic keys and equations were computed locally from the generated operands; unreferenced model keys were removed."
            if note not in output.limitations:
                output.limitations.append(note)
        return output

    def run(self, state: dict[str, Any]) -> AssessmentOutput:
        request, knowledge = validated_inputs(state)
        plan = PedagogyOutput.model_validate(state["pedagogical_plan"])
        generated = external_generation("assessment_agent", {key: state[key] for key in ("request", "knowledge", "pedagogical_plan", "lesson_content", "revision_context") if state.get(key)}, AssessmentOutput)
        return self.finalize_output(generated)
