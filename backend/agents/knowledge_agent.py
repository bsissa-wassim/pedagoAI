"""Sourced curriculum/pedagogy retrieval with bounded optional ReAct actions."""

import json
import re
import unicodedata
from itertools import zip_longest
from pathlib import Path
from typing import Any

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError
from toon_format import dumps

from backend.rag.ingestion import DEFAULT_CONFIG_PATH, load_index_config
from backend.rag.loaders import parse_toon
from backend.rag.retrieval import RetrievalService, RetrievedHit
from config.loader import load_registry
from config.settings import Settings
from schemas.knowledge import DocumentaryResult, KnowledgeAgentOutput, ToolTrace
from schemas.request import SessionRequest
from schemas.state import WorkflowState
from tools.knowledge_tools import knowledge_tools
from backend.services.settings import runtime_config

DEFAULT_AGENT_CONFIG = Path(__file__).resolve().parents[2] / "config" / "knowledge_agent.toon"


def _tokens(text: str) -> set[str]:
    value = "".join(c for c in unicodedata.normalize("NFKD", text.lower()) if not unicodedata.combining(c))
    words = re.findall(r"[^\W_]+", value.replace("ـ", ""), flags=re.UNICODE)
    return {word[2:] if word.startswith("ال") and len(word) > 3 else word for word in words if len(word) > 2}


class KnowledgeAgent:
    def __init__(
        self, *, service: RetrievalService | None = None,
        config_path: str | Path = DEFAULT_AGENT_CONFIG, index_config_path: str | Path = DEFAULT_CONFIG_PATH,
    ):
        self.rules = parse_toon(Path(config_path).read_text(encoding="utf-8"))
        self.registry = load_registry(Settings().registry_path)
        declared = {agent["id"] for agent in self.registry["agents"]}
        if "knowledge_agent" not in declared:
            raise ValueError("Knowledge Agent is not declared in the external agent registry.")
        for key in ("max_tool_calls", "curriculum_top_k", "pedagogy_top_k", "candidate_pool",
                    "max_context_chars", "max_result_chars", "cache_size"):
            if type(self.rules[key]) is not int or self.rules[key] <= 0:
                raise ValueError("Invalid Knowledge Agent configuration: " + key)
        if self.rules["max_tool_calls"] < 3:
            raise ValueError("At least three tool calls are required for the essential workflow.")
        self.service = service
        self.index_config_path = Path(index_config_path)

    def _anchored(self, request: SessionRequest, hits: list[RetrievedHit]) -> bool:
        query = _tokens(request.topic)
        aliases = [set().union(*(_tokens(value) for value in values)) for values in self.rules["topic_aliases"].values()]
        expanded = query | set().union(*(values for values in aliases if values & query))
        for hit in hits:
            data = json.loads(hit.content)["data"]
            evidence = _tokens(str(data.get("description", "")) + " " + " ".join(str(item) for item in data.get("contents", [])))
            if expanded & evidence:
                return True
        return False

    def run(self, state: WorkflowState) -> KnowledgeAgentOutput:
        output = KnowledgeAgentOutput(status="error")
        try:
            request = SessionRequest.model_validate(state.get("request"))
        except ValidationError as error:
            return KnowledgeAgentOutput(status="needs_clarification", limitations=[
                "Invalid or unsupported session request: " + "; ".join(
                    ".".join(str(part) for part in item["loc"]) + ": " + item["msg"] for item in error.errors()
                )
            ])
        if (request.grade != self.rules["grade"] or request.subject not in self.rules["subjects"]
                or request.language not in self.rules["languages"]):
            return KnowledgeAgentOutput(status="needs_clarification", limitations=["The session is outside the configured scope."])
        try:
            service = self.service
            if service is None:
                service = RetrievalService(load_index_config(self.index_config_path), self.rules,
                                           source_registry=self.registry["source_registry"])
                self.service = service
            tools = knowledge_tools(service, request)
            output.limitations.extend([
                "Pedagogical results are compatibility candidates; final selection belongs to the Pedagogy Agent.",
            ])
            if not service.graph.available():
                output.limitations.append("GraphRAG is unavailable; no concept relations are invented.")

            def call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
                if len(output.tool_traces) >= self.rules["max_tool_calls"]:
                    raise RuntimeError("Knowledge Agent tool-call limit reached.")
                if name not in tools:
                    raise ValueError("Unavailable or disallowed tool: " + name)
                try:
                    result = tools[name].invoke(arguments)
                    identifiers = sorted({item["chunk_id"] for key in ("hits", "units", "assessment_criteria")
                                          for item in result.get(key, [])})
                    output.tool_traces.append(ToolTrace(tool=name, arguments=arguments, status=result["status"], chunk_ids=identifiers))
                    return result
                except Exception as error:
                    output.tool_traces.append(ToolTrace(tool=name, arguments=arguments, status="error", error=str(error)))
                    raise

            curriculum = call("load_curriculum", {})
            if not curriculum["hits"]:
                output.status = "insufficient_evidence"
                output.limitations.append("No verified official curriculum is indexed for this session.")
                return output
            output.curriculum_id = curriculum["hits"][0]["metadata"]["document_id"]
            root_hit = RetrievedHit(**curriculum["hits"][0])
            root_data = json.loads(root_hit.content)["data"]
            competencies = {key: root_data[key] for key in ("domain_competency", "terminal_competency", "terminal_competencies") if root_data.get(key)}
            if competencies:
                proof = service.documentary(root_hit, data_override=competencies)
                if proof is not None:
                    output.competency_components.append(proof)
                    output.source_evidence.append(proof)
            retrieved = call("retrieve_curriculum", {})
            official = [RetrievedHit(**item) for item in retrieved["hits"]
                        if item.get("lexical_score") or item["distance"] is not None and item["distance"] <= self.rules["max_distance"]]
            output.status = "success" if official else "insufficient_evidence"
            if official and not self._anchored(request, official):
                output.status = "needs_clarification"
                output.limitations.append("Semantic neighbors were found, but the topic has no verified lexical or configured bilingual anchor; teacher clarification is required.")

            pedagogical: list[RetrievedHit] = []
            if output.status == "success":
                objective_data = [json.loads(hit.content)["data"] for hit in official]
                query = dumps({
                    "topic": request.topic, "official_objectives": objective_data,
                    "competencies": [json.loads(item["content"])["data"].get("competency_component") for item in retrieved["units"]],
                    "class_profile": request.class_profile, "duration_minutes": request.duration_minutes,
                    "resources": request.resources, "instructions": request.instructions,
                })
                response = call("retrieve_pedagogy", {"query": query})
                pedagogical = [RetrievedHit(**item) for item in response["hits"]]

            units = [RetrievedHit(**item) for item in retrieved["units"]]
            criteria = [RetrievedHit(**item) for item in retrieved["assessment_criteria"]]
            candidates: list[RetrievedHit] = []
            for group in zip_longest(official, pedagogical, units, criteria):
                candidates.extend(hit for hit in group if hit is not None)
            self._merge(output, service, candidates)
            if "query_knowledge_graph" in tools and output.source_evidence:
                graph = call("query_knowledge_graph", {"chunk_ids": [item.chunk_id for item in output.source_evidence[:8]]})
                output.concept_nodes = graph["nodes"]
                output.concept_edges = graph["edges"]
                output.limitations.extend(graph.get("limitations", []))

            output.limitations.append("Knowledge retrieval completed deterministically without an LLM.")
            self._limit(output)
            if output.status == "success" and not output.official_objectives:
                output.status = "insufficient_evidence"
                output.limitations.append("No intact official objective fits the returned context budget.")
        except Exception as error:
            output.status = "error"
            output.limitations.append(type(error).__name__ + ": " + str(error))
        return output

    def _merge(self, output: KnowledgeAgentOutput, service: RetrievalService, hits: list[RetrievedHit]) -> None:
        known = {item.chunk_id for item in output.source_evidence}
        for hit in hits:
            if hit.chunk_id in known:
                continue
            document = service.documentary(hit)
            if document is None:
                output.limitations.append("An oversized documentary item was omitted intact: " + hit.chunk_id)
                continue
            metadata = hit.metadata
            if metadata["source_type"] == "official_curriculum":
                kind = metadata["chunk_type"]
                if kind == "learning_objective":
                    output.official_objectives.append(document)
                    data = json.loads(hit.content)["data"]
                    if data.get("contents"):
                        output.learning_contents.append(document.model_copy(update={"content": dumps({"contents": data["contents"]})}))
                elif kind == "unit":
                    output.matched_units.append(document)
                    data = json.loads(hit.content)["data"]
                    if data.get("competency_component"):
                        selected = {key: data[key] for key in ("competency_component", "terminal_competency") if data.get(key)}
                        output.competency_components.append(document.model_copy(update={"content": dumps(selected)}))
                elif kind == "assessment_criterion":
                    output.assessment_criteria.append(document)
            else:
                output.pedagogical_references.append(document)
                category = metadata["source_type"]
                groups = {"differentiated_learning": output.differentiation_strategies,
                          "active_learning": output.active_learning_strategies,
                          "formative_assessment": output.formative_assessment_methods}
                if category in groups:
                    groups[category].append(document)
                if metadata.get("bloom_candidates"):
                    output.bloom_candidates.append(document)
                if metadata.get("prerequisites"):
                    output.prerequisites.append(document.model_copy(update={"content": dumps({"prerequisites": metadata["prerequisites"]})}))
            output.source_evidence.append(document)
            known.add(hit.chunk_id)
        self._limit(output)

    def _limit(self, output: KnowledgeAgentOutput) -> None:
        graph_budget = self.rules["max_context_chars"] // 8
        while len(output.concept_nodes) > 2 and len(json.dumps(output.concept_nodes, ensure_ascii=False)) > graph_budget * 2 // 3:
            output.concept_nodes.pop()
        kept_ids = {item["id"] for item in output.concept_nodes}
        output.concept_edges = [edge for edge in output.concept_edges if edge["source"] in kept_ids and edge["target"] in kept_ids]
        while output.concept_edges and len(json.dumps([output.concept_nodes, output.concept_edges], ensure_ascii=False)) > graph_budget:
            output.concept_edges.pop()
        while len(output.concept_nodes) > 2 and len(json.dumps(output.concept_nodes, ensure_ascii=False)) > graph_budget:
            output.concept_nodes.pop()
        node_ids = {item["id"] for item in output.concept_nodes}
        output.concept_edges = [edge for edge in output.concept_edges if edge["source"] in node_ids and edge["target"] in node_ids]
        if len(output.model_dump_json()) <= self.rules["max_context_chars"]:
            return
        notice = "Context budget enforced by omitting whole documentary items; objective contents were never split."
        if notice not in output.limitations:
            output.limitations.append(notice)
        while output.source_evidence and len(output.model_dump_json()) > self.rules["max_context_chars"]:
            # Keep at least one official objective and one pedagogical candidate
            # before additional units/criteria; downstream strategy selection needs both.
            protected = {items[0].chunk_id for items in (output.official_objectives, output.pedagogical_references) if items}
            candidates = [item for item in output.source_evidence if item.chunk_id not in protected]
            identifier = (candidates or output.source_evidence)[-1].chunk_id
            for name in type(output).model_fields:
                value = getattr(output, name)
                if isinstance(value, list) and value and isinstance(value[0], DocumentaryResult):
                    setattr(output, name, [item for item in value if item.chunk_id != identifier])

    def node(self, state: WorkflowState) -> dict[str, Any]:
        """Return only the state key owned by this agent."""
        return {"knowledge": self.run(state).model_dump(mode="json")}

    def build_graph(self) -> Any:
        graph = StateGraph(WorkflowState)
        graph.add_node("knowledge_agent", self.node)
        graph.add_edge(START, "knowledge_agent")
        graph.add_edge("knowledge_agent", END)
        return graph.compile()
