
from typing import Literal

from mcp.server.fastmcp import FastMCP

from sysml_parser import get_sysml_model_summary as summarize_model


mcp = FastMCP("Vehicle-SysML-Server")


@mcp.tool()
def get_sysml_model_summary(
    model_name: Literal["VehicleSystem"]
) -> dict:
    """
    Read the local VehicleSystem SysML model and return
    its parts, attributes, ports, connections, and actions.

    This tool is read-only and supports only VehicleSystem.
    """
    return summarize_model(model_name)


if __name__ == "__main__":
    mcp.run(transport="stdio")
