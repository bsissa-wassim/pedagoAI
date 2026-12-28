"""Internal LangGraph tools bound to an immutable, validated session scope."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from typing import Any, Literal

from langchain_core.tools import BaseTool, tool

from backend.rag.retrieval import RetrievalService, RetrievedHit
from schemas.request import SessionRequest


def knowledge_tools(service: RetrievalService, request: SessionRequest) -> dict[str, BaseTool]:
    def pack(hits: list[RetrievedHit]) -> list[dict[str, Any]]:
        return [asdict(hit) for hit in hits]

    @tool
    def load_curriculum() -> dict[str, Any]:
        """Load the official curriculum document for the validated country, grade and subject."""
        return {"status": "success", "hits": pack(service.load_curriculum(request))}

    @tool
    def retrieve_curriculum(query: str | None = None) -> dict[str, Any]:
        """Retrieve official objectives, associated contents, units and assessment criteria within session scope."""
        with ThreadPoolExecutor(max_workers=2) as executor:
            objectives = executor.submit(service.retrieve_curriculum, request, query)
            assessment = executor.submit(service.assessment, request)
            hits, criteria = objectives.result(), assessment.result()
        unit_ids = sorted({hit.metadata["unit_id"] for hit in hits if hit.metadata.get("unit_id")})
        return {"status": "success", "hits": pack(hits), "units": pack(service.units(request, unit_ids)),
                "assessment_criteria": pack(criteria)}

    @tool
    def retrieve_pedagogy(query: str) -> dict[str, Any]:
        """Retrieve contextual pedagogical candidates, distinguishing scope constraints from flexible preferences."""
        return {"status": "success", "hits": pack(service.retrieve_pedagogy(request, query))}

    @tool
    def search_vector(query: str, collection: Literal["curriculum", "pedagogy"] = "curriculum") -> dict[str, Any]:
        """Perform a bounded vector search; session scope cannot be overridden."""
        hits = service.retrieve_curriculum(request, query) if collection == "curriculum" else service.retrieve_pedagogy(request, query)
        return {"status": "success", "hits": pack(hits)}

    @tool
    def get_source(source_id: str) -> dict[str, Any]:
        """Get a verified indexed chunk by identifier, respecting the validated session scope."""
        return {"status": "success", "hits": pack(service.get_source(request, source_id))}

    functions = (load_curriculum, retrieve_curriculum, retrieve_pedagogy, search_vector, get_source)
    tools = {function.name: function for function in functions}
    if service.graph.available():
        @tool
        def query_knowledge_graph(chunk_ids: list[str]) -> dict[str, Any]:
            """Retrieve a bounded, sourced subgraph anchored to verified in-scope chunks."""
            return {"status": "success", **service.query_knowledge_graph(request, chunk_ids)}

        tools[query_knowledge_graph.name] = query_knowledge_graph
    return tools
