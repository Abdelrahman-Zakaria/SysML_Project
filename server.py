from pathlib import Path
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

# 1. Name your MCP server
mcp = MCPServer("sysml-workspace-reader")

# 2. Lock file access strictly to the ./models folder (Security rule)
APPROVED_DIR = (Path(__file__).parent / "models").resolve()


# 3. Expose one read-only tool to the AI
@mcp.tool()
def read_sysml_model(filename: str) -> str:
    """Read a .sysml model file from the approved models directory (read-only)."""
    target = (APPROVED_DIR / filename).resolve()

    # Block path-traversal attacks (e.g., trying to read "../server.py")
    if target.parent != APPROVED_DIR or target.suffix != ".sysml":
        raise ToolError("Access denied: file must be a .sysml file directly inside ./models.")

    if not target.is_file():
        raise ToolError(f"Model file '{filename}' was not found in ./models.")

    return target.read_text(encoding="utf-8")


if __name__ == "__main__":
    # 4. Run locally over standard input/output (stdio)
    mcp.run(transport="stdio")