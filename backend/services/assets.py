"""Integrity-checked assets rendered by the real Mermaid MCP service."""

import base64
import hashlib
import html
import json
import os
import re
from typing import Any

from backend.rag.ingestion import PROJECT_ROOT
from backend.services.settings import runtime_config, storage_path
from mcp_clients.transport import MCPToolClient
from schemas.generation import VisualAsset, VisualRequest


class AssetService:
    def __init__(self):
        self.root = storage_path("assets")
        self.root.mkdir(parents=True, exist_ok=True)
        self.config = runtime_config()

    def _save(self, request: VisualRequest, data: bytes, extension: str, *, source: dict[str, Any],
              license_name: str, status: str) -> VisualAsset:
        digest = hashlib.sha256(data).hexdigest()
        identifier = "asset_" + hashlib.sha256((digest + request.visual_id + request.objective_id).encode()).hexdigest()[:24]
        path = self.root / (identifier + extension)
        asset = VisualAsset(
            asset_id=identifier, visual_id=request.visual_id, objective_id=request.objective_id,
            type=request.type, asset_path=path.relative_to(PROJECT_ROOT).as_posix(),
            description=request.description, alt_text=request.description,
            source={**source, "content_hash": digest}, license=license_name, validation_status=status,
        )
        if not path.exists():
            path.write_bytes(data)
        (self.root / (identifier + ".json")).write_text(asset.model_dump_json(), encoding="utf-8")
        return asset

    def get_asset(self, identifier: str) -> VisualAsset:
        if not re.fullmatch(r"asset_[0-9a-f]{24}", identifier):
            raise ValueError("Invalid asset identifier.")
        asset = VisualAsset.model_validate_json((self.root / (identifier + ".json")).read_text(encoding="utf-8"))
        path = (PROJECT_ROOT / asset.asset_path).resolve()
        if not path.is_relative_to(self.root.resolve()) or not path.is_file():
            raise ValueError("Asset is unavailable.")
        if hashlib.sha256(path.read_bytes()).hexdigest() != asset.source["content_hash"]:
            raise ValueError("Asset integrity verification failed.")
        return asset

    def generate_diagram(self, request: VisualRequest) -> VisualAsset:
        if request.data.get("nodes"):
            return self.render_concept_graph(request)
        labels = request.data.get("labels")
        if not isinstance(labels, list) or not labels:
            raise ValueError("A diagram requires actual nodes or labels; no placeholder is rendered.")
        nodes = [{"id": str(index), "label": str(label)} for index, label in enumerate(labels[:10])]
        return self.render_concept_graph(request.model_copy(update={"data": {"nodes": nodes, "edges": []}}))

    def render_mermaid(self, request: VisualRequest) -> VisualAsset:
        """Render with the configured MCP service; never substitute a local placeholder."""
        if os.getenv("ALLOW_EXTERNAL_GENERATION", "false").lower() != "true":
            raise RuntimeError("Mermaid MCP must be enabled and configured.")
        url = os.getenv("MCP_MERMAID_URL")
        command = os.getenv("MCP_MERMAID_COMMAND")
        if not url and not command:
            raise RuntimeError("Mermaid MCP must be enabled and configured.")
        nodes = request.data.get("nodes", [])
        edges = request.data.get("edges", [])
        if not nodes or len(nodes) > self.config["limits"]["graph_max_nodes"] or len(edges) > self.config["limits"]["graph_max_edges"]:
            raise ValueError("Diagram data is empty or exceeds the configured graph bounds.")
        valid_ids = {str(node["id"]): f"n{index}" for index, node in enumerate(nodes)}
        if len(valid_ids) != len(nodes):
            raise ValueError("Diagram node IDs must be unique.")
        lines = ["flowchart TD"]
        for node in nodes:
            identifier = valid_ids[str(node["id"])]
            label = html.escape(str(node.get("label", node["id"]))).replace("\n", " ")
            lines.append(f'  {identifier}["{label}"]')
        for edge in edges:
            source, target = str(edge.get("source", "")), str(edge.get("target", ""))
            if source not in valid_ids or target not in valid_ids:
                raise ValueError("Diagram edge references an unknown node.")
            label = html.escape(str(edge.get("label", ""))).replace("\n", " ")
            suffix = f'|"{label}"|' if label else ""
            lines.append(f"  {valid_ids[source]} -->{suffix} {valid_ids[target]}")
        mermaid = "\n".join(lines)
        tool_name = os.getenv("MCP_MERMAID_TOOL", "render")
        result = MCPToolClient(url or "", token=os.getenv("MCP_MERMAID_TOKEN"), command=command,
                              args=json.loads(os.getenv("MCP_MERMAID_ARGS", "[]")),
                              timeout_seconds=self.config["limits"]["generation_timeout_seconds"]).invoke(
                tool_name,
                {"code": mermaid} if tool_name == "render" else {
                    "visual_id": request.visual_id,
                    "objective_id": request.objective_id,
                    "mermaid": mermaid,
                    "description": request.description,
                },
            )
        if result.get("mime_type") == "image/png":
            data = base64.b64decode(result["image_base64"], validate=True)
            if not data.startswith(b"\x89PNG\r\n\x1a\n"):
                raise ValueError("Mermaid MCP returned invalid PNG bytes.")
            return self._save(request, data, ".png", source={"kind": "mcp_mermaid", "tool": tool_name, "mermaid": mermaid, "input_data": request.data},
                              license_name="original", status="needs_teacher_review")
        svg = result.get("svg")
        if isinstance(svg, str):
            data = svg.encode("utf-8")
        else:
            encoded = result.get("svg_base64")
            if not isinstance(encoded, str):
                raise ValueError("Mermaid MCP returned neither SVG nor PNG data.")
            try:
                data = base64.b64decode(encoded, validate=True)
            except Exception as error:
                raise ValueError("Mermaid MCP returned invalid base64 data.") from error
        if not data.lstrip().startswith(b"<svg") or b"</svg>" not in data:
            raise ValueError("Mermaid MCP returned invalid SVG data.")
        return self._save(
            request, data, ".svg",
            source={"kind": "mcp_mermaid", "tool": tool_name, "mermaid": mermaid, "input_data": request.data},
            license_name="original",
            status="needs_teacher_review",
        )

    def render_concept_graph(self, request: VisualRequest) -> VisualAsset:
        return self.render_mermaid(request)
