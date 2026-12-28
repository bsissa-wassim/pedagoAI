"""One reproducible real HTTP/SSE experiment; never substitutes generated results."""

import argparse
import hashlib
import json
import time
import urllib.request
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--request", type=Path, default=Path("tests/fixtures/live_lesson.json"))
    parser.add_argument("--output", type=Path, default=Path("output/verification/local"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    payload = json.loads(args.request.read_text(encoding="utf-8"))
    (args.output / "request.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    request = urllib.request.Request(args.base_url + "/api/runs", data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=15) as response:
        run_id = json.load(response)["id"]
    print("run=" + run_id, flush=True)
    previous = {}
    with (args.output / "events.jsonl").open("w", encoding="utf-8") as events:
        with urllib.request.urlopen(args.base_url + "/api/runs/" + run_id + "/events", timeout=360) as stream:
            for line in stream:
                if not line.startswith(b"data: "):
                    continue
                state = json.loads(line[6:])
                statuses = {key: value["status"] for key, value in state["agents"].items()}
                if statuses != previous:
                    event = {"observed_at": time.time(), "agents": statuses}
                    events.write(json.dumps(event) + "\n")
                    print(json.dumps({key: value for key, value in statuses.items() if previous.get(key) != value}), flush=True)
                    previous = statuses
                if state["status"] != "Running":
                    break
    with urllib.request.urlopen(args.base_url + "/api/runs/" + run_id, timeout=10) as response:
        state = json.load(response)
    (args.output / "result.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    if state["status"] != "Completed":
        raise RuntimeError("Real experiment failed: " + str(state.get("agent_errors") or state.get("error")))
    assert all(value["status"] == "Completed" for value in state["agents"].values())
    assert state["results"]["validation_report"]["status"] == "ready_for_review"
    for name in ("pedagogy_agent", "content_agent", "visual_agent", "assessment_agent"):
        metrics = state["agents"][name]
        assert metrics["provider"] == "ollama" and metrics["completion_tokens"] > 0 and metrics["gpu_bytes"] > 0
    visuals = state["results"]["visual_assets"]
    assets = visuals["diagrams"] + ([visuals["concept_graph"]] if visuals.get("concept_graph") else [])
    assert assets and any(item["status"] == "Completed" for item in state["mcp_calls"])
    for asset in assets:
        assert asset["source"]["kind"] == "mcp_mermaid"
        with urllib.request.urlopen(args.base_url + "/api/assets/" + asset["asset_id"], timeout=10) as response:
            data = response.read()
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        assert hashlib.sha256(data).hexdigest() == asset["source"]["content_hash"]
        (args.output / (asset["asset_id"] + ".png")).write_bytes(data)
    summary = {"run_id": run_id, "status": state["status"], "wall_seconds": state["finished_at"] - state["started_at"],
        "agents": state["agents"], "tool_calls": len(state["tools"]), "mcp_calls": state["mcp_calls"],
        "teacher_approval": "pending", "evaluation_scope": "One functional integration case; no learning-outcome or retrieval-accuracy study."}
    (args.output / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    main()
