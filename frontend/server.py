"""Thin local HTTP/SSE adapter around the existing LangGraph workflow."""

import asyncio
import json
import os
import time
import uuid
import re
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.routing import Route, Mount
from starlette.staticfiles import StaticFiles
from langchain_core.callbacks import BaseCallbackHandler

from backend.rag.ingestion import PROJECT_ROOT
from backend.services.settings import runtime_config
from schemas.request import SessionRequest

WEB = Path(__file__).parent / "web"
AGENTS = {
    "knowledge_agent": "knowledge", "pedagogy_agent": "pedagogical_plan",
    "content_agent": "lesson_content", "visual_agent": "visual_assets",
    "assessment_agent": "assessment", "validation_agent": "validation_report",
}
jobs = {}
active_job = None


@dataclass
class Job:
    id: str
    status: str = "Running"
    started_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    agents: dict = field(default_factory=lambda: {name: {
        "status": "Pending", "seconds": 0, "running_since": None, "attempts": 0,
        "model": None, "provider": None, "prompt_tokens": None, "completion_tokens": None,
        "cost": None, "tool_calls": 0, "gpu_bytes": None, "error": None,
    } for name in AGENTS})
    tools: dict = field(default_factory=dict)
    mcp: dict = field(default_factory=dict)
    state: dict = field(default_factory=dict)
    error: str | None = None
    revision: int = 0
    changed: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None
    metric_run_ids: list = field(default_factory=list)

    def notify(self):
        self.revision += 1
        self.changed.set()

    def snapshot(self):
        return {"id": self.id, "status": self.status, "started_at": self.started_at,
                "finished_at": self.finished_at, "agents": self.agents,
                "tools": list(self.tools.values()), "mcp_calls": list(self.mcp.values()),
                "error": self.error, "lesson": self.state.get("lesson"),
                "results": {key: self.state.get(key) for key in AGENTS.values()},
                "agent_errors": self.state.get("agent_errors") or {}}


def find_job(run_id):
    if run_id in jobs:
        return jobs[run_id]
    if not re.fullmatch(r"web_[0-9a-f]{32}", run_id):
        return None
    path = PROJECT_ROOT / "output/web-runs" / (run_id + ".json")
    if not path.exists():
        return None
    saved = json.loads(path.read_text(encoding="utf-8"))
    snapshot = saved["snapshot"]
    job = Job(run_id)
    for key in ("status", "started_at", "finished_at", "agents", "error"):
        setattr(job, key, snapshot[key])
    job.tools = {item["id"]: item for item in snapshot["tools"]}
    job.mcp = {item["id"]: item for item in snapshot["mcp_calls"]}
    job.state = saved["state"]
    job.metric_run_ids = saved.get("metric_run_ids", [])
    jobs[run_id] = job
    return job


def update_metrics(job):
    path = PROJECT_ROOT / "output/execution.jsonl"
    records = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                record = json.loads(line)
                if record.get("run_id") in [job.id, *job.metric_run_ids]:
                    records.append(record)
            except json.JSONDecodeError:
                continue  # Another thread may still be appending its final line.
    for name, agent in job.agents.items():
        rows = [record for record in records if record.get("agent_id") == name]
        if not rows:
            if name in {"knowledge_agent", "validation_agent"}:
                agent.update(provider="deterministic", model="Local checks / retrieval", prompt_tokens=0,
                             completion_tokens=0, cost=0)
            continue
        prompt, completion, costs = [], [], []
        for row in rows:
            usage = row.get("usage") or row
            if usage.get("prompt_tokens") is not None:
                prompt.append(usage["prompt_tokens"])
            if usage.get("completion_tokens") is not None:
                completion.append(usage["completion_tokens"])
            if usage.get("cost") is not None:
                costs.append(usage["cost"])
        agent.update(model=rows[-1].get("model"), provider=rows[-1].get("provider"),
                     prompt_tokens=sum(prompt) if prompt else None,
                     completion_tokens=sum(completion) if completion else None,
                     cost=sum(costs) if costs else None, gpu_bytes=rows[-1].get("gpu_bytes"))


async def execute(job, payload, *, initial_state=None, entry_point="initialize_request"):
    global active_job
    from config.loader import load_registry
    from config.settings import Settings
    from orchestration.graph import build_graph
    from mcp_clients.transport import mcp_observer

    loop = asyncio.get_running_loop()

    def mcp_event(event):
        def commit():
            job.mcp[event["id"]] = event
            job.notify()
        loop.call_soon_threadsafe(commit)

    token = mcp_observer.set(mcp_event)
    previous_run_id = os.environ.get("PEDAGOAI_RUN_ID")
    os.environ["PEDAGOAI_RUN_ID"] = job.id
    starts = {}
    try:
        def handle(event):
            name, kind = event.get("name"), event["event"]
            run_id = event.get("run_id")
            timestamp = event.get("timestamp", time.perf_counter())
            if name in AGENTS and kind == "on_chain_start":
                starts[run_id] = timestamp
                agent = job.agents[name]
                agent.update(status="Running", running_since=time.time(), error=None, attempts=agent["attempts"] + 1)
                job.notify()
            elif name in AGENTS and kind == "on_chain_end":
                agent = job.agents[name]
                if run_id in starts:
                    agent["seconds"] += timestamp - starts.pop(run_id)
                output = event.get("data", {}).get("output") or {}
                value = output.get(AGENTS[name]) or {}
                failure = (output.get("agent_errors") or {}).get(name)
                unsuccessful = value.get("status") in {"error", "blocked", "needs_revision", "needs_clarification", "insufficient_evidence"}
                agent.update(status="Failed" if failure or unsuccessful else "Completed", running_since=None,
                             error=failure.get("message") if failure else "; ".join(value.get("limitations", []))[:500] if unsuccessful else None)
                job.state.update({key: value for key, value in output.items() if key in AGENTS.values()})
                update_metrics(job)
                job.notify()
            elif kind == "on_tool_start":
                parent = event.get("metadata", {}).get("langgraph_node")
                job.tools[run_id] = {"id": run_id, "name": name, "agent": parent, "status": "Running"}
                if parent in job.agents:
                    job.agents[parent]["tool_calls"] += 1
                job.notify()
            elif kind == "on_tool_end" and run_id in job.tools:
                output = event.get("data", {}).get("output")
                job.tools[run_id]["status"] = "Failed" if isinstance(output, dict) and output.get("status") == "error" else "Completed"
                job.notify()
        class Monitor(BaseCallbackHandler):
            """Forward actual synchronous runnable events without estimating scheduling."""
            def __init__(self):
                self.names = {}
                self.tool_names = {}

            def send(self, kind, name, run_id, output=None, metadata=None):
                event = {"name": name, "event": kind, "run_id": str(run_id),
                         "data": {"output": output}, "metadata": metadata or {}, "timestamp": time.perf_counter()}
                loop.call_soon_threadsafe(handle, event)

            def on_chain_start(self, serialized, inputs, *, run_id, metadata=None, **kwargs):
                name = kwargs.get("name") or (serialized or {}).get("name")
                self.names[run_id] = name
                self.send("on_chain_start", name, run_id, metadata=metadata)

            def on_chain_end(self, outputs, *, run_id, **kwargs):
                self.send("on_chain_end", self.names.pop(run_id, None), run_id, outputs)

            def on_tool_start(self, serialized, input_str, *, run_id, metadata=None, **kwargs):
                name = serialized.get("name")
                self.tool_names[run_id] = name
                self.send("on_tool_start", name, run_id, metadata=metadata)

            def on_tool_end(self, output, *, run_id, **kwargs):
                self.send("on_tool_end", self.tool_names.pop(run_id, None), run_id, output)

            def on_tool_error(self, error, *, run_id, **kwargs):
                self.send("on_tool_end", self.tool_names.pop(run_id, None), run_id, {"status": "error"})

        def worker():
            graph = build_graph(load_registry(Settings().registry_path), entry_point=entry_point)
            options = {"configurable": {"thread_id": job.id}, "recursion_limit": 50, "callbacks": [Monitor()]}
            for _ in graph.stream(initial_state if initial_state is not None else {"request": payload}, options, stream_mode="updates"):
                pass
            return dict(graph.get_state(options).values)

        # The existing synchronous workflow preserves interrupt context on Python 3.10.
        job.state = await asyncio.to_thread(worker)
        update_metrics(job)
        lesson = job.state.get("lesson") or {}
        job.status = "Completed" if lesson.get("status") == "ready_for_review" else "Failed"
        if job.status == "Failed":
            report = job.state.get("validation_report") or {}
            job.error = report.get("summary_fr") or "The workflow needs clarification or a correction. Review the agent results."
    except Exception as error:
        job.status = "Failed"
        job.error = str(error)[:500] if isinstance(error, (RuntimeError, ValueError)) else type(error).__name__ + ": workflow execution stopped."
        for agent in job.agents.values():
            if agent["status"] == "Running":
                if agent["running_since"]:
                    agent["seconds"] += time.time() - agent["running_since"]
                agent.update(status="Failed", error=job.error, running_since=None)
    finally:
        job.finished_at = time.time()
        job.notify()
        mcp_observer.reset(token)
        if previous_run_id is None:
            os.environ.pop("PEDAGOAI_RUN_ID", None)
        else:
            os.environ["PEDAGOAI_RUN_ID"] = previous_run_id
        active_job = None
        path = PROJECT_ROOT / "output/web-runs" / (job.id + ".json")
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"snapshot": job.snapshot(), "state": job.state,
                                    "metric_run_ids": job.metric_run_ids}, ensure_ascii=False), encoding="utf-8")


async def home(request):
    return FileResponse(WEB / "index.html")


async def configuration(request):
    config = runtime_config()
    return JSONResponse({"request_schema": SessionRequest.model_json_schema(),
                         "generation_mode": config["generation_mode"],
                         "model": os.getenv("LOCAL_LLM_MODEL"),
                         "agent_ids": list(AGENTS)})


async def create_run(request):
    global active_job
    if active_job is not None:
        return JSONResponse({"error": "A lesson is already running. Wait for it to finish.", "run_id": active_job}, status_code=409)
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        return JSONResponse({"error": "Send an application/json lesson request."}, status_code=415)
    try:
        body = await request.body()
        if len(body) > 32768:
            return JSONResponse({"error": "The lesson request is too large."}, status_code=413)
        payload = SessionRequest.model_validate_json(body).model_dump(mode="json")
    except ValidationError as error:
        return JSONResponse({"error": "Check the lesson parameters.", "fields": [
            {"field": ".".join(map(str, item["loc"])), "message": item["msg"]} for item in error.errors()]}, status_code=422)
    # Reading the body yields to the event loop; another request may have started.
    if active_job is not None:
        return JSONResponse({"error": "A lesson is already running. Wait for it to finish.", "run_id": active_job}, status_code=409)
    if len(jobs) >= 20:
        oldest = next((key for key, value in jobs.items() if value.status != "Running"), None)
        if oldest:
            jobs.pop(oldest)
    job = Job("web_" + uuid.uuid4().hex)
    jobs[job.id] = job
    active_job = job.id
    job.task = asyncio.create_task(execute(job, payload))
    return JSONResponse({"id": job.id}, status_code=202)


async def get_run(request):
    job = find_job(request.path_params["run_id"])
    return JSONResponse(job.snapshot() if job else {"error": "Run not found. Generate a new lesson or open a saved experiment."}, status_code=200 if job else 404)


async def run_events(request):
    job = find_job(request.path_params["run_id"])
    if job is None:
        return JSONResponse({"error": "Run not found."}, status_code=404)

    async def events():
        revision = -1
        while True:
            if revision != job.revision:
                revision = job.revision
                yield "event: snapshot\ndata: " + json.dumps(job.snapshot(), ensure_ascii=True) + "\n\n"
            if job.status != "Running" and revision == job.revision:
                break
            job.changed.clear()
            if revision != job.revision:
                continue
            try:
                await asyncio.wait_for(job.changed.wait(), timeout=15)
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"
    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


async def retry_run(request):
    global active_job
    if active_job is not None:
        return JSONResponse({"error": "A lesson is already running. Wait for it to finish."}, status_code=409)
    source = find_job(request.path_params["run_id"])
    if source is None or source.status != "Failed":
        return JSONResponse({"error": "Select a finished run with a failed step."}, status_code=400)
    from orchestration.routing import revision_router
    from config.loader import load_registry
    from config.settings import Settings
    failed = [name for name in AGENTS if source.agents[name]["status"] == "Failed" and name != "validation_agent"]
    target = failed[0] if failed else "validation_agent"
    if request.headers.get("content-type", "").split(";")[0] == "application/json":
        try:
            selected = (await request.json()).get("target")
        except (ValueError, AttributeError):
            return JSONResponse({"error": "Invalid retry request."}, status_code=400)
        if selected is not None:
            if selected not in AGENTS:
                return JSONResponse({"error": "Unknown retry target."}, status_code=400)
            target = selected
    if active_job is not None:
        return JSONResponse({"error": "A lesson is already running. Wait for it to finish."}, status_code=409)
    if "visual_agent" in failed and "assessment_agent" in failed:
        target = "content_agent"  # Existing upstream route reaches both branches.
    state = deepcopy(source.state)
    state["teacher_decision"] = {"action": "regenerate", "selected_targets": [target]}
    if target == "validation_agent":
        state.update(validation_report=None, lesson=None)
    else:
        state.update(revision_router(state, load_registry(Settings().registry_path)))
    state["teacher_decision"] = None
    job = Job("web_" + uuid.uuid4().hex)
    job.started_at = source.started_at
    job.agents = deepcopy(source.agents)
    job.tools, job.mcp = deepcopy(source.tools), deepcopy(source.mcp)
    job.metric_run_ids = [*source.metric_run_ids, source.id]
    for name, key in AGENTS.items():
        if state.get(key) is None:
            job.agents[name].update(status="Pending", running_since=None, error=None)
    jobs[job.id], active_job = job, job.id
    job.task = asyncio.create_task(execute(job, state["request"], initial_state=state, entry_point=target))
    return JSONResponse({"id": job.id}, status_code=202)


async def asset(request):
    from backend.services.assets import AssetService
    try:
        value = AssetService().get_asset(request.path_params["asset_id"])
        path = (PROJECT_ROOT / value.asset_path).resolve()
        return FileResponse(path, headers={"X-Content-Type-Options": "nosniff"})
    except (ValueError, OSError):
        return JSONResponse({"error": "The asset is unavailable or failed integrity verification."}, status_code=404)


app = Starlette(routes=[Route("/", home), Route("/api/config", configuration),
    Route("/api/runs", create_run, methods=["POST"]), Route("/api/runs/{run_id}", get_run),
    Route("/api/runs/{run_id}/retry", retry_run, methods=["POST"]),
    Route("/api/runs/{run_id}/events", run_events), Route("/api/assets/{asset_id}", asset),
    Mount("/static", StaticFiles(directory=WEB), name="static")])


if __name__ == "__main__":
    import uvicorn
    runtime_config()
    uvicorn.run(app, host=os.getenv("PEDAGOAI_HOST", "127.0.0.1"), port=int(os.getenv("PEDAGOAI_PORT", "8000")))
