"""Canonical request shape and Pydantic validation at the agent boundary."""

from typing import Literal

from typing_extensions import NotRequired, TypedDict

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, JsonValue as ValidatedJsonValue, field_validator

from schemas.common import JsonObject

Subject = Literal["mathematics", "science", "arabic"]
Grade = Literal[1]


class LessonRequest(TypedDict):
    subject: Subject
    grade: Grade
    topic: str
    duration_minutes: int
    language: str
    class_profile: NotRequired[str | JsonObject]
    resources: NotRequired[list[str]]
    instructions: NotRequired[str]
    visual_preferences: NotRequired[JsonObject]


class SessionRequest(BaseModel):
    """Runtime validation, accepting canonical fields and the teacher UI aliases."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)
    subject: Subject = Field(validation_alias=AliasChoices("subject", "matiere"))
    grade: Grade = Field(validation_alias=AliasChoices("grade", "annee"))
    topic: str = Field(min_length=1, validation_alias=AliasChoices("topic", "sujet"))
    duration_minutes: int = Field(gt=0, strict=True, validation_alias=AliasChoices("duration_minutes", "duree"))
    language: Literal["ar", "fr"] = Field(validation_alias=AliasChoices("language", "langue"))
    class_profile: str | dict[str, ValidatedJsonValue] | None = Field(default=None, validation_alias=AliasChoices("class_profile", "niveau"))
    resources: list[str] | None = Field(default=None, validation_alias=AliasChoices("resources", "ressources"))
    instructions: str | None = None
    visual_preferences: dict[str, ValidatedJsonValue] | None = None

    @field_validator("grade", mode="before")
    @classmethod
    def require_integer_grade(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("grade must be an integer")
        return value

    @field_validator("topic")
    @classmethod
    def normalize_topic(cls, value: str) -> str:
        return " ".join(value.split())
