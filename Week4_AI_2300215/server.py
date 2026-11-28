import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from pydantic import Field, ValidationError

# Ensure Python can import tools.py from this same folder regardless of where VS Code runs it
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tools import ElementIdInput, get_element_details

# 1. Create the MCP server instance
mcp = MCPServer("sysml-model-server")


# 2. Expose ONE read-only, deterministic tool
@mcp.tool()
def inspect_sysml_element(
    element_id: str = Field(
        ...,
        pattern=r"^(REQ|BLK)-\d{3}$",
        description="Exact SysML element ID formatted as REQ-XXX or BLK-XXX (e.g., REQ-101 or BLK-204).",
    )
) -> dict:
    """Read-only lookup for a single SysML element by its exact ID."""
    try:
        validated_args = ElementIdInput(element_id=element_id)
    except ValidationError as exc:
        return {
            "status": "error",
            "code": "INVALID_ARGS",
            "message": exc.errors()[0]["msg"],
        }

    return get_element_details(validated_args)


# 3. Start the server over local stdio transport
if __name__ == "__main__":
    mcp.run(transport="stdio")