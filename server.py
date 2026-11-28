
import json
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations


# --------------------------------------------------
# 1. Server Initialization
# --------------------------------------------------

mcp = FastMCP("SysML Project MCP Server")


# --------------------------------------------------
# 2. Locate the project data file
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "project.json"


# --------------------------------------------------
# 3. Define the output structure
# --------------------------------------------------

class Requirement(BaseModel):
    id: str
    description: str


class ProjectRequirementsResult(BaseModel):
    status: Literal["success", "not_found"]
    project_id: str
    project_name: str | None = None
    requirements_count: int
    requirements: list[Requirement]
    message: str | None = None


# --------------------------------------------------
# 4. Define the MCP Tool
# --------------------------------------------------

@mcp.tool(
    name="get_project_requirements",
    title="Get Project Requirements",
    description=(
        "Read the requirements of a project using its project ID. "
        "This tool is strictly read-only and does not modify project data."
    ),
    annotations=ToolAnnotations(
        read_only_hint=True,
        open_world_hint=False
    )
)
def get_project_requirements(
    project_id: Annotated[
        str,
        Field(
            min_length=1,
            max_length=30,
            description="The ID of the project, for example EV-001."
        )
    ]
) -> ProjectRequirementsResult:
    """
    Retrieve all requirements belonging to a project.

    Permissions:
    - Read-only access to data/project.json.
    - No file modifications.
    - No deletion.
    - No external network access.
    """

    # Check that the data file exists
    if not DATA_FILE.is_file():
        raise RuntimeError("Project data file was not found.")

    # Read the JSON file
    with DATA_FILE.open("r", encoding="utf-8") as file:
        data = json.load(file)

    # Check whether the requested project exists
    if data.get("project_id") != project_id:
        return ProjectRequirementsResult(
            status="not_found",
            project_id=project_id,
            requirements_count=0,
            requirements=[],
            message="Project not found."
        )

    # Return project requirements
    requirements = [
        Requirement(
            id=item["id"],
            description=item["description"]
        )
        for item in data["requirements"]
    ]

    return ProjectRequirementsResult(
        status="success",
        project_id=data["project_id"],
        project_name=data["project_name"],
        requirements_count=len(requirements),
        requirements=requirements
    )


# --------------------------------------------------
# 5. Start the MCP Server
# --------------------------------------------------

if __name__ == "__main__":
    mcp.run()
