"""Bounded visual tool selection, preserving valid assets during partial revisions."""

from typing import Any

from backend.services.assets import AssetService
from backend.services.settings import runtime_config
from backend.services.generation import external_generation
from schemas.generation import ContentOutput, VisualAsset, VisualOutput, VisualPlan
from tools.visual_tools import visual_tools


class VisualAgent:
    def __init__(self):
        self.assets = AssetService()

    @staticmethod
    def finalize_requests(state, content, requests):
        """Apply teacher media policy and compile exact arithmetic data without another LLM call."""
        required = bool((state["request"].get("visual_preferences") or {}).get("required"))
        result = []
        for request in requests:
            if required:
                request = request.model_copy(update={"required": True})
            if request.type == "concept_graph" and not request.data.get("nodes"):
                spec = getattr(content, "concept_map_spec", {})
                graph_requests = [item for item in requests if item.type == "concept_graph"]
                if len(graph_requests) == 1 and isinstance(spec.get("nodes"), list) and spec["nodes"]:
                    # Reuse the actual course graph instead of inventing a replacement.
                    request = request.model_copy(update={"data": {
                        "nodes": spec["nodes"], "edges": spec.get("edges", []),
                        "origin": "proposed_teaching_adaptation", "source_refs": content.source_refs,
                        "data_from": "lesson_content.concept_map_spec",
                    }})
            if request.type in {"diagram", "concept_graph"} and not request.data.get("nodes") and not request.data.get("labels"):
                topic = state["request"]["topic"].lower()
                example = next((item for item in content.worked_examples
                    if isinstance(item.get("operands"), list) and len(item["operands"]) == 2
                    and all(type(n) is int and 0 <= n <= 20 for n in item["operands"])
                    and item.get("answer") == sum(item["operands"])), None)
                if example and ("جمع" in topic or "addition" in topic):
                    left, right = example["operands"]
                    total = left + right
                    data = {"nodes": [{"id": "left", "label": f"{left}: " + "● " * left},
                                      {"id": "right", "label": f"{right}: " + "● " * right},
                                      {"id": "sum", "label": f"{total}: " + "● " * total}],
                            "edges": [{"source": "left", "target": "sum", "label": "+"},
                                      {"source": "right", "target": "sum", "label": "+"}],
                            "origin": "computed_arithmetic", "operands": [left, right], "sum": total,
                            "source_refs": content.source_refs}
                    request = request.model_copy(update={"data": data})
                else:
                    raise ValueError("A diagram requires structured nodes or labels, not only a description.")
            result.append(request)
        return result

    def run(self, state: dict[str, Any], *, reuse_plan: bool = False) -> VisualOutput:
        content = ContentOutput.model_validate(state["lesson_content"])
        tools = visual_tools(self.assets)
        result = VisualOutput()
        previous = state.get("visual_assets")
        saved = VisualOutput.model_validate(previous) if reuse_plan and previous else None
        plan = external_generation("visual_agent", {
            "request": state["request"], "visual_requests": [item.model_dump(mode="json") for item in content.visual_requests],
            "concept_map_spec": content.concept_map_spec,
            "knowledge": state["knowledge"],
        }, VisualPlan) if content.visual_requests and saved is None else None
        requests = saved.visual_requests if saved is not None else plan.visual_requests if plan is not None else content.visual_requests
        if plan is not None:
            originals = {item.visual_id: item for item in content.visual_requests}
            for index, item in enumerate(requests):
                original = originals.get(item.visual_id)
                if original is None or (item.objective_id, item.required) != (original.objective_id, original.required):
                    raise ValueError("Visual plan changed a requested identifier or required flag.")
                if not item.data and original.data:
                    # A planner may omit unchanged data; preserve the course's real spec.
                    requests[index] = item.model_copy(update={"data": original.data})
            if {item.visual_id for item in requests} != set(originals):
                raise ValueError("Visual plan omitted a course visual request.")
            result.generation_mode = runtime_config()["generation_mode"]
        if saved is not None:
            result.generation_mode = saved.generation_mode
        requests = self.finalize_requests(state, content, requests)
        result.visual_requests = requests
        budget = next(item["max_tool_calls"] for item in runtime_config()["agent_budgets"] if item["id"] == "visual_agent")
        selection = (state.get("revision_context") or {}).get("selected_sections", [])
        if previous and selection:
            old = VisualOutput.model_validate(previous)
            result.diagrams = [asset for asset in old.diagrams if asset.visual_id not in selection]
            result.concept_graph = old.concept_graph if old.concept_graph and old.concept_graph.visual_id not in selection else None
        names = {"diagram": "generate_diagram", "concept_graph": "render_concept_graph"}
        for request in requests:
            if selection and request.visual_id not in selection:
                continue
            name = names[request.type]
            if len(result.tool_traces) >= budget:
                result.unavailable_assets.append({"visual_id": request.visual_id, "reason": "Visual tool budget exhausted.", "required": request.required})
                continue
            try:
                response = tools[name].invoke({"request": request.model_dump(mode="json")})
                result.tool_traces.append({"tool": name, "visual_id": request.visual_id, "status": response["status"]})
                if response["status"] != "success":
                    result.unavailable_assets.append({"visual_id": request.visual_id, "reason": response.get("reason"), "required": request.required})
                    continue
                asset = VisualAsset.model_validate(response["asset"])
                self.assets.get_asset(asset.asset_id)
                if request.type == "concept_graph":
                    result.concept_graph = asset
                else:
                    result.diagrams.append(asset)
            except Exception as error:
                result.asset_errors.append({"visual_id": request.visual_id, "reason": str(error), "required": request.required})
                result.tool_traces.append({"tool": name, "visual_id": request.visual_id, "status": "error"})
        if any(item.get("required") for item in result.unavailable_assets + result.asset_errors):
            result.status = "blocked"
        return result
