"""Runtime contracts shared by the actual generative agents."""

from schemas.knowledge import KnowledgeAgentOutput
from schemas.request import SessionRequest


def validated_inputs(state):
    request = SessionRequest.model_validate(state["request"])
    knowledge = KnowledgeAgentOutput.model_validate(state["knowledge"])
    if knowledge.status != "success" or not knowledge.official_objectives:
        raise ValueError("Verified official learning objectives are required before generation.")
    return request, knowledge
