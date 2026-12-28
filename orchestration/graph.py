"""LangGraph typed-state workflow for the PedagoAI MVP."""

from typing import Any, Protocol

from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from backend.agents.assessment_agent import AssessmentAgent
from backend.agents.content_agent import ContentAgent
from backend.agents.knowledge_agent import KnowledgeAgent
from backend.agents.pedagogy_agent import PedagogyAgent
from backend.agents.validation_agent import ValidationAgent
from backend.agents.visual_agent import VisualAgent
from orchestration.nodes import assemble_export, assemble_lesson, initialize_request, join_outputs, teacher_review
from orchestration.routing import revision_router, route_next
from schemas.common import JsonObject
from schemas.state import WorkflowState


class Workflow(Protocol):
    def invoke(self, state: WorkflowState) -> WorkflowState:
        ...


def build_graph(registry: JsonObject, *, entry_point: str = "initialize_request") -> Workflow:
    knowledge = KnowledgeAgent()
    pedagogy = PedagogyAgent()
    content = ContentAgent()
    visual = VisualAgent()
    assessment = AssessmentAgent()
    validation = ValidationAgent()

    def agent_node(agent_id, key, agent):
        def run(state):
            try:
                value = agent.run(state).model_dump(mode="json")
                return {key: value, "agent_errors": {agent_id: None}}
            except Exception as error:
                # Schema errors can embed full model outputs; expose field names only.
                from pydantic import ValidationError
                if isinstance(error, ValidationError):
                    message = "Invalid fields: " + ", ".join(".".join(map(str, item["loc"])) for item in error.errors())
                elif isinstance(error, (RuntimeError, ValueError)):
                    message = str(error)[:400]
                else:
                    message = "Agent execution failed; inspect local integration configuration."
                return {key: None, "agent_errors": {agent_id: {
                    "agent_id": agent_id, "error_type": type(error).__name__, "message": message}}}
        return run

    def validate(state):
        errors = state.get("agent_errors") or {}
        if errors:
            from schemas.generation import ValidationOutput, ValidationIssue
            return {"validation_report": ValidationOutput(status="blocked", checks=[], source_trace=[],
                revision_targets=[], summary_fr="An agent failed; no complete lesson can be approved.",
                issues=[ValidationIssue(code="agent_execution_failed", severity="blocking", affected_agent=name,
                    affected_section="output", evidence=error, correction_suggestion="Resolve the reported error, then regenerate.")
                    for name, error in errors.items()]).model_dump(mode="json")}
        return agent_node("validation_agent", "validation_report", validation)(state)

    def usable(state, key):
        return (state.get(key) or {}).get("status") == "success"

    def initialize(state):
        result = initialize_request(state.get("request") if isinstance(state.get("request"), dict) else state)
        result.update({key: None for key in ("knowledge", "pedagogical_plan", "lesson_content", "visual_assets",
                                            "assessment", "validation_report", "teacher_decision", "final_artifact", "lesson")})
        result["agent_errors"] = {key: None for key in (state.get("agent_errors") or {})}
        return result

    graph = StateGraph(WorkflowState)
    graph.add_node("initialize_request", initialize)
    graph.add_node("knowledge_agent", agent_node("knowledge_agent", "knowledge", knowledge))
    graph.add_node("pedagogy_agent", agent_node("pedagogy_agent", "pedagogical_plan", pedagogy))
    graph.add_node("content_agent", agent_node("content_agent", "lesson_content", content))
    graph.add_node("visual_agent", agent_node("visual_agent", "visual_assets", visual))
    graph.add_node("assessment_agent", agent_node("assessment_agent", "assessment", assessment))
    graph.add_node("join_outputs", join_outputs)
    graph.add_node("validation_agent", validate)
    graph.add_node("revision_router", lambda state: revision_router(state, registry))
    graph.add_node("teacher_review", teacher_review)
    graph.add_node("prepare_review", assemble_lesson)
    graph.add_node("assemble_export", assemble_export)

    if entry_point not in {"initialize_request", "knowledge_agent", "pedagogy_agent", "content_agent", "visual_agent", "assessment_agent", "validation_agent"}:
        raise ValueError("Unsupported workflow entry point.")
    graph.add_edge(START, entry_point)
    graph.add_conditional_edges(
        "initialize_request",
        lambda state: "knowledge_agent" if state.get("request") else "prepare_review",
        {"knowledge_agent": "knowledge_agent", "prepare_review": "prepare_review"},
    )
    graph.add_conditional_edges(
        "knowledge_agent",
        lambda state: "pedagogy_agent" if usable(state, "knowledge") else "prepare_review",
        {"prepare_review": "prepare_review", "pedagogy_agent": "pedagogy_agent"},
    )
    graph.add_conditional_edges(
        "pedagogy_agent",
        lambda state: "content_agent" if usable(state, "pedagogical_plan") else "prepare_review",
        {"prepare_review": "prepare_review", "content_agent": "content_agent"},
    )
    graph.add_conditional_edges("content_agent", lambda state: ["visual_agent", "assessment_agent"] if usable(state, "lesson_content") else ["prepare_review"],
                                {key: key for key in ("visual_agent", "assessment_agent", "prepare_review")})
    graph.add_edge("visual_agent", "join_outputs")
    graph.add_edge("assessment_agent", "join_outputs")
    graph.add_edge("join_outputs", "validation_agent")
    graph.add_conditional_edges(
        "validation_agent",
        lambda state: route_next(state, registry),
        {"revision_router": "revision_router", "teacher_review": "prepare_review", "end": END},
    )
    graph.add_conditional_edges(
        "revision_router",
        lambda state: (state.get("revision_context") or {}).get("targets", ["pedagogy_agent"])[0],
        {
            "knowledge_agent": "knowledge_agent",
            "pedagogy_agent": "pedagogy_agent",
            "content_agent": "content_agent",
            "visual_agent": "visual_agent",
            "assessment_agent": "assessment_agent",
        },
    )
    graph.add_conditional_edges(
        "teacher_review",
        lambda state: {
            "approve": "assemble_export",
            "regenerate": "revision_router",
            "cancel": "end",
        }.get((state.get("teacher_decision") or {}).get("action", "pending"), "pending"),
        {"assemble_export": "assemble_export", "revision_router": "revision_router", "end": END, "pending": END},
    )
    graph.add_edge("assemble_export", END)
    graph.add_edge("prepare_review", "teacher_review")
    return graph.compile(checkpointer=MemorySaver())
