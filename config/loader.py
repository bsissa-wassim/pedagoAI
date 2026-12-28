"""Cached loading of the existing external TOON agent registry."""

from functools import lru_cache
from pathlib import Path

from backend.rag.loaders import parse_toon
from schemas.common import JsonObject


@lru_cache(maxsize=4)
def load_registry(path: Path) -> JsonObject:
    """Decode the registry once per process and require its core structures."""
    registry = parse_toon(path.read_text(encoding="utf-8-sig"))
    if not isinstance(registry.get("agents"), list) or not isinstance(registry.get("source_registry"), list):
        raise ValueError("Invalid agent or source registry.")
    return registry
