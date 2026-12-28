"""Single actual LLM backend. Missing configuration and failures are explicit."""

from backend.services.settings import runtime_config


def external_generation(agent_id, payload, output_type):
    if runtime_config()["generation_mode"] != "ollama":
        raise RuntimeError("Only the configured Ollama backend is supported; no template fallback exists.")
    from backend.services.local_llm import OllamaStructuredGenerator
    return OllamaStructuredGenerator().generate(agent_id, payload, output_type)
