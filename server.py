
from mcp.server import MCPServer

from domain import get_model_requirements as retrieve_model_requirements


# Create the MCP server
mcp = MCPServer("SysML Requirements Explorer")


@mcp.tool()
def get_model_requirements(model_id: str) -> dict:
    """
    Retrieve the requirements of a system model using its ID.
    """
    return retrieve_model_requirements(model_id)


if __name__ == "__main__":
    mcp.run()
