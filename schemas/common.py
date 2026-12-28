"""Shared JSON-compatible types without framework dependencies."""

from typing import Literal, TypeAlias, Union

JsonValue: TypeAlias = Union[
    None, bool, int, float, str, list["JsonValue"], dict[str, "JsonValue"]
]
JsonObject: TypeAlias = dict[str, JsonValue]
AgentId: TypeAlias = Literal[
    "knowledge_agent", "pedagogy_agent", "content_agent",
    "visual_agent", "assessment_agent", "validation_agent",
]
