
from pydantic import ValidationError

from schemas import (
    ModelQuery,
    Requirement,
    ModelRequirements
)


PROJECT_MODELS = {
    "EV-001": {
        "requirements": [
            {
                "id": "REQ-001",
                "name": "Fast Charging",
                "description": "The vehicle should support fast charging."
            },
            {
                "id": "REQ-002",
                "name": "Battery Monitoring",
                "description": "The system should monitor battery status."
            }
        ]
    }
}


def get_model_requirements(model_id: str) -> dict:
    """Retrieve requirements using a model ID."""

    try:
        query = ModelQuery(model_id=model_id)
    except ValidationError as exc:
        return {
            "error": "Invalid model_id",
            "details": exc.errors(include_url=False)
        }

    model = PROJECT_MODELS.get(query.model_id)

    if model is None:
        return {
            "error": f"Model '{query.model_id}' was not found."
        }

    result = ModelRequirements(
        model_id=query.model_id,
        requirements=[
            Requirement.model_validate(item)
            for item in model["requirements"]
        ]
    )

    return result.model_dump()
