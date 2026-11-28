from mcp.server.mcpserver import MCPServer

mcp = MCPServer("SysML v2 Read-only")

MODEL_INDEX = {
    "Elevator::DoorController": {
        "kind": "PartDefinition",
        "states": ["Closed", "Opening", "Open", "Closing"],
        "requirements": ["REQ-DOOR-01", "REQ-DOOR-02"]
    }
}


@mcp.tool()
def get_model_element(element_id: str) -> dict:
    """Read one approved element from the model index."""

    if not element_id or not element_id.strip():
        return {"ok": False, "error": "invalid_element_id"}

    element = MODEL_INDEX.get(element_id)

    if element is None:
        return {"ok": False, "error": "element_not_found"}

    return {
        "ok": True,
        "element_id": element_id,
        "element": element
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")