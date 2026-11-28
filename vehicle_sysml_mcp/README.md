
# Vehicle System SysML MCP Server

A local, read-only, deterministic MCP server for reading a
synthetic SysML v2 Vehicle System model.

## Requirements

- Python 3.11 or later
- MCP Python SDK
- Pydantic
- pytest

## Project Structure

```text
vehicle_sysml_mcp/
├── server.py
├── models.py
├── sysml_parser.py
├── data/
│   └── VehicleSystem.sysml
├── tests/
├── .vscode/
│   └── mcp.json
├── requirements.txt
└── .gitignore
```

## Setup

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run Python Tests

```powershell
python -m pytest -v
```

## Run the MCP Server Directly

```powershell
python server.py
```

The server uses the stdio transport.
Stop it with Ctrl+C when running directly.

## MCP Tool

Tool name:

`get_sysml_model_summary`

Input:

```json
{
  "model_name": "VehicleSystem"
}
```

The tool reads the allowlisted local model file and returns
the extracted parts, attributes, ports, connections, and actions.

## Permissions

Allowed:
- Read the allowlisted VehicleSystem.sysml file.
- Parse supported declarations.
- Return structured data.

Not allowed:
- Modify or delete model files.
- Accept arbitrary file paths.
- Access other model names.
- Make network requests.

## Parser Limitations

This project uses a small deterministic regular-expression
parser for a deliberately limited synthetic SysML subset.

It is not a complete SysML v2 parser or validator.

## VS Code

The MCP server configuration is stored in:

`.vscode/mcp.json`

Open the workspace in VS Code, start the `vehicle-sysml`
MCP server, and invoke `get_sysml_model_summary` through Copilot.

No provider token is required by this local server.
