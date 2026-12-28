"""Project paths; no provider or credentials are configured."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    registry_path: Path = Path(__file__).resolve().parents[1] / "agents.toon"
    knowledge_base_path: Path = Path(__file__).resolve().parents[1] / "knowledge_base"
