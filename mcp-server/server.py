from mcp.server.mcpserver import MCPServer

# Create a local MCP server
mcp = MCPServer("SysML_Server")

# Synthetic project data for this lab.
# In the real project, this can be loaded from
# a validated SysML model using a read-only parser.
ELEVATOR_STATES = [
    "Idle",
    "MovingUp",
    "MovingDown",
    "DoorOpening",
    "DoorClosing",
    "Emergency",
]


@mcp.tool()
def get_elevator_states(include_emergency: bool = True) -> dict:
    """
    Return the states defined in the synthetic
    elevator model.

    This tool is read-only and does not modify files.
    """
    states = list(ELEVATOR_STATES)

    if not include_emergency:
        states.remove("Emergency")

    return {
        "model": "SmartElevator",
        "states": states,
        "read_only": True,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")