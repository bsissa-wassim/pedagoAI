"""Prepare student sections and exact examples aligned with the sourced plan."""

from typing import Any

from backend.services.inputs import validated_inputs
from backend.services.generation import external_generation
from schemas.generation import ContentOutput, PedagogyOutput


class ContentAgent:
    @staticmethod
    def finalize_output(request: dict[str, Any], generated: ContentOutput) -> ContentOutput:
        graph_requests = [item for item in generated.visual_requests if item.type == "concept_graph"]
        if len(graph_requests) == 1 and generated.concept_map_spec.get("nodes"):
            generated.visual_requests = [item.model_copy(update={"data": {
                "nodes": generated.concept_map_spec["nodes"], "edges": generated.concept_map_spec.get("edges", []),
                "origin": "proposed_teaching_adaptation", "source_refs": generated.source_refs,
                "data_from": "lesson_content.concept_map_spec",
            }}) if item.type == "concept_graph" and not item.data.get("nodes") else item for item in generated.visual_requests]
        if (request.get("visual_preferences") or {}).get("required"):
            if not generated.visual_requests:
                raise ValueError("The request requires a visualization, but the model returned none.")
            generated.visual_requests = [item.model_copy(update={"required": True}) for item in generated.visual_requests]
        return generated

    def run(self, state: dict[str, Any]) -> ContentOutput:
        request, knowledge = validated_inputs(state)
        plan = PedagogyOutput.model_validate(state["pedagogical_plan"])
        generated = external_generation("content_agent", {key: state[key] for key in ("request", "knowledge", "pedagogical_plan", "revision_context") if state.get(key)}, ContentOutput)
        return self.finalize_output(request.model_dump(mode="json"), generated)
