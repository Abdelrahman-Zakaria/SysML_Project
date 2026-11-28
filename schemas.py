
from pydantic import BaseModel, Field, field_validator


class ModelQuery(BaseModel):
    """Input required to retrieve a system model."""

    model_id: str = Field(min_length=1)

    @field_validator("model_id", mode="before")
    @classmethod
    def clean_model_id(cls, value: str) -> str:
        return value.strip()


class Requirement(BaseModel):
    """A single system requirement."""

    id: str
    name: str
    description: str


class ModelRequirements(BaseModel):
    """Requirements belonging to a system model."""

    model_id: str
    requirements: list[Requirement]
