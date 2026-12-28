"""LangGraph tool wrappers for deterministic media and optional MCP services."""

from typing import Any

from langchain_core.tools import BaseTool, tool

from backend.services.assets import AssetService
from schemas.generation import VisualRequest


def visual_tools(service: AssetService) -> dict[str, BaseTool]:
    @tool
    def generate_diagram(request: dict[str, Any]) -> dict[str, Any]:
        """Render a deterministic labeled diagram without a generative image service."""
        return {"status": "success", "asset": service.generate_diagram(VisualRequest.model_validate(request)).model_dump(mode="json")}

    @tool
    def render_concept_graph(request: dict[str, Any]) -> dict[str, Any]:
        """Render the supplied sourced subgraph with the configured Mermaid MCP tool."""
        return {"status": "success", "asset": service.render_concept_graph(VisualRequest.model_validate(request)).model_dump(mode="json")}

    @tool
    def get_asset(asset_id: str) -> dict[str, Any]:
        """Verify the asset file and return its actual metadata."""
        return {"status": "success", "asset": service.get_asset(asset_id).model_dump(mode="json")}

    return {function.name: function for function in (generate_diagram, render_concept_graph, get_asset)}
