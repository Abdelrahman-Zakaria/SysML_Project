import re
from pathlib import Path
from typing import Annotated
from pydantic import Field
from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

WORKSPACE_ROOT = Path(__file__).resolve().parent
DECLARATION_PATTERN = re.compile(
    r"^\s*(package|part\s+def|port\s+def|action\s+def|requirement\s+def)\s+([A-Za-z_][A-Za-z0-9_]*)"
)

mcp = MCPServer("sysml-model-inspector")


def _tool_error(code: str, message: str) -> CallToolResult:
    return CallToolResult(
        content=[TextContent(type="text", text=f"{code}: {message}")],
        isError=True,
    )


@mcp.tool()
def inspect_sysml_declarations(
    relative_path: Annotated[
        str,
        Field(description="Relative path to a .sysml file inside the workspace (e.g., 'fixtures/elevator_stub.sysml')."),
    ]
) -> dict:
    """Extract deterministic structural declarations and line numbers from a local SysML v2 file."""
    target = (WORKSPACE_ROOT / relative_path).resolve()

    if not target.is_relative_to(WORKSPACE_ROOT):
        return _tool_error("AccessDenied", "Path escapes the approved workspace directory.")
    if target.suffix.lower() != ".sysml":
        return _tool_error("InvalidFileType", "Only .sysml files are allowed.")
    if not target.is_file():
        return _tool_error("FileNotFound", f"SysML file not found: {relative_path}")

    declarations = []
    content = target.read_text(encoding="utf-8")
    for line_number, line in enumerate(content.splitlines(), start=1):
        match = DECLARATION_PATTERN.match(line)
        if match:
            kind = " ".join(match.group(1).split())
            name = match.group(2)
            declarations.append({"line": line_number, "kind": kind, "name": name})

    return {
        "file": target.relative_to(WORKSPACE_ROOT).as_posix(),
        "declaration_count": len(declarations),
        "declarations": declarations,
    }


if __name__ == "__main__":
    mcp.run(transport="stdio")