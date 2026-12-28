"""Build a sourced proposed lesson plan with an exact integer time budget."""

from typing import Any

from backend.services.inputs import validated_inputs
from backend.services.generation import external_generation
from schemas.generation import PedagogyOutput


class PedagogyAgent:
    def run(self, state: dict[str, Any]) -> PedagogyOutput:
        request, knowledge = validated_inputs(state)
        generated = external_generation("pedagogy_agent", {key: state[key] for key in ("request", "knowledge", "revision_context") if state.get(key)}, PedagogyOutput)
        return generated
