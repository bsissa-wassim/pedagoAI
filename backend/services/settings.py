"""Central runtime configuration; secrets remain in the environment."""

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from backend.rag.ingestion import PROJECT_ROOT
from backend.rag.loaders import parse_toon


@lru_cache(maxsize=1)
def runtime_config() -> dict[str, Any]:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    config = parse_toon((PROJECT_ROOT / "config/mvp.toon").read_text(encoding="utf-8"))
    config["generation_mode"] = os.getenv("PEDAGOAI_GENERATION_MODE", config["generation_mode"])
    if config["generation_mode"] != "ollama":
        raise ValueError("Unsupported generation mode.")
    config["limits"]["generation_timeout_seconds"] = int(os.getenv("LOCAL_LLM_TIMEOUT_SECONDS", "300"))
    config["limits"]["max_automatic_revision_rounds"] = int(os.getenv("PEDAGOAI_MAX_REVISIONS", "1"))
    for budget in config["agent_budgets"]:
        budget["max_output_tokens"] = int(os.getenv("PEDAGOAI_MAX_TOKENS_" + budget["id"].upper()) or budget["max_output_tokens"])
    return config


def storage_path(key: str) -> Path:
    path = (PROJECT_ROOT / runtime_config()["storage"][key]).resolve()
    if not path.is_relative_to(PROJECT_ROOT.resolve()):
        raise ValueError("Runtime storage must remain within the project.")
    path.parent.mkdir(parents=True, exist_ok=True)
    return path
