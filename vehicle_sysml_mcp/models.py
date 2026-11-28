
from typing import Literal
from pydantic import BaseModel, ConfigDict


class ModelRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    model_name: Literal["VehicleSystem"]


class ModelSummary(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    model_name: str
    status: Literal["success"]
    parts: list[str]
    attributes: list[str]
    ports: list[str]
    connections: list[str]
    actions: list[str]

    parts_count: int
    attributes_count: int
    ports_count: int
    connections_count: int
    actions_count: int
