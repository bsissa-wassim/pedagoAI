"""GPU-backed local Ollama generation using existing models, never downloading them."""

import json
import os
import subprocess
import time
import threading
import urllib.request
from urllib.parse import urlparse

from jsonschema import validate, ValidationError as SchemaValidationError

from backend.rag.ingestion import PROJECT_ROOT
from backend.services.settings import runtime_config
from backend.services.prompts import system_prompt, compact_context, constrained_output_schema

_gpu_lock = threading.Lock()
_audit_lock = threading.Lock()


def local_request(path: str, body: dict | None = None) -> dict:
    timeout = int(os.getenv("LOCAL_LLM_TIMEOUT_SECONDS", "300"))
    if os.getenv("LOCAL_LLM_TRANSPORT", "http") == "wsl":
        project = str(PROJECT_ROOT).replace("\\", "/")
        script = "/mnt/" + project[0].lower() + project[2:] + "/tools/ollama_bridge.py"
        args = ["wsl.exe", "--distribution", os.getenv("LOCAL_LLM_WSL_DISTRO", "Ubuntu-24.04"),
                "--exec", "python3", script]
        result = subprocess.run(args, input=json.dumps({"path": path, "body": body, "timeout": timeout}),
                                text=True, encoding="utf-8", capture_output=True, timeout=timeout + 15)
        if not result.stdout.strip():
            raise RuntimeError("WSL Ollama bridge failed: " + result.stderr.replace("\x00", "")[:200])
        response = json.loads(result.stdout)
        if result.returncode or response.get("bridge_error"):
            raise RuntimeError("WSL Ollama request failed: " + str(response.get("message", "bridge error")))
        return response
    base = os.getenv("LOCAL_LLM_BASE_URL", "http://127.0.0.1:11434")
    url = urlparse(base)
    if url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Local generation requires an Ollama loopback URL.")
    request = urllib.request.Request(base.rstrip("/") + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


class OllamaStructuredGenerator:
    def generate(self, agent_id, payload, output_type):
        config = runtime_config()
        model = os.getenv("LOCAL_LLM_MODEL_" + agent_id.upper()) or os.getenv("LOCAL_LLM_MODEL")
        if not model:
            raise RuntimeError("LOCAL_LLM_MODEL is required; no model will be pulled automatically.")
        budget = next(item["max_output_tokens"] for item in config["agent_budgets"] if item["id"] == agent_id)
        schema = constrained_output_schema(agent_id, payload, output_type)
        from toon_format import dumps
        request = {"model": model, "stream": False, "think": False, "format": schema, "keep_alive": "30m",
            "messages": [{"role": "system", "content": system_prompt(agent_id)},
                         {"role": "user", "content": dumps(compact_context(agent_id, payload))}],
            "options": {"temperature": 0, "num_predict": budget, "num_ctx": int(os.getenv("LOCAL_LLM_CONTEXT", "8192")),
                        "num_gpu": int(os.getenv("LOCAL_LLM_GPU_LAYERS", "-1"))}}
        started = time.monotonic()
        # LangGraph branches remain independent, but share one GPU model allocation.
        with _gpu_lock:
            result = local_request("/api/chat", request)
            processes = local_request("/api/ps").get("models", [])
        active = next((item for item in processes if item.get("name") == model or item.get("model") == model), {})
        gpu_bytes = active.get("size_vram", 0)
        record = {"run_id": os.getenv("PEDAGOAI_RUN_ID", "interactive"), "agent_id": agent_id, "provider": "ollama",
                  "model": result.get("model", model), "status": "received", "seconds": round(time.monotonic()-started, 2),
                  "prompt_tokens": result.get("prompt_eval_count"), "completion_tokens": result.get("eval_count"),
                  "generation_seconds": round(result.get("eval_duration", 0) / 1e9, 2),
                  "finish_reason": result.get("done_reason"), "gpu_bytes": gpu_bytes,
                  "loaded_bytes": active.get("size"), "cost": 0}
        path = PROJECT_ROOT / "output/execution.jsonl"
        path.parent.mkdir(exist_ok=True)
        with _audit_lock, path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record) + "\n")
        if os.getenv("LOCAL_LLM_REQUIRE_GPU", "true").lower() == "true" and gpu_bytes <= 0:
            raise RuntimeError("Ollama returned a completion but GPU residency was not verified.")
        if not result.get("done") or result.get("done_reason") == "length":
            raise RuntimeError("Local model exceeded its bounded output budget.")
        output = json.loads(result["message"]["content"])
        try:
            validate(output, schema)
        except SchemaValidationError as error:
            raise RuntimeError("Local model schema validation failed at " + ".".join(map(str, error.absolute_path))) from None
        value = output_type.model_validate(output)
        if "generation_mode" in output_type.model_fields:
            value.generation_mode = "ollama"
        return value
