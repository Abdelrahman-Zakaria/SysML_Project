
# MCP Lab - SysML Project Server

## 1. Project Overview

This lab implements a local Python MCP Server
that exposes one read-only and deterministic
tool for retrieving project requirements.

The project uses synthetic data representing
an EV Charging System.

## 2. Project Structure

- server.py: Python MCP server implementation.
- data/project.json: Synthetic project data.
- .mcp.json: VS Code MCP configuration.
- requirements.txt: Python dependencies.
- screenshots/: Test evidence.

## 3. Installation

Create a virtual environment:

python -m venv .venv

Activate it on Windows:

.venv\Scripts\Activate.ps1

Install dependencies:

python -m pip install -r requirements.txt

## 4. Server Command

Start the server:

python server.py

The server uses STDIO transport.

For MCP Inspector:

mcp dev server.py

## 5. Tool Specification

Tool Name:
get_project_requirements

Description:
Retrieve project requirements using a project ID.

Input:
- project_id: string
- Minimum length: 1
- Maximum length: 30

Output:
- status
- project_id
- project_name
- requirements_count
- requirements
- message (when applicable)

## 6. Permissions

The tool has read-only access to:

data/project.json

The tool does not:
- Modify project data.
- Delete files.
- Write files.
- Access external networks.
- Require provider API tokens.

MCP annotations:
- readOnlyHint = true
- openWorldHint = false

These annotations are behavioral hints,
not a replacement for operating-system security.

## 7. Expected Output

Input:

{
  "project_id": "EV-001"
}

Expected result:

{
  "status": "success",
  "project_id": "EV-001",
  "project_name": "EV Charging System",
  "requirements_count": 3
}

The complete output also includes
the three project requirements.

## 8. Test Cases

Test 1: Valid project ID
Input: EV-001
Expected: success, 3 requirements.

Test 2: Unknown project ID
Input: UNKNOWN-999
Expected: not_found, 0 requirements.

Test 3: Empty project ID
Input: ""
Expected: input validation error.

## 9. VS Code Configuration

Configuration file:
.mcp.json

Transport:
stdio

Server:
sysmlProjectServer

Available tool:
get_project_requirements

## 10. Permission Evidence

Server trust prompt:
[Record actual result]

Tool approval prompt:
[Record actual result]

## 11. Test Evidence

- screenshots/inspector-tools.png
- screenshots/inspector-success.png
- screenshots/inspector-not-found.png
-  screenshots/inspector-not-allowed.png
- screenshots/vscode-tool-call.png

## 12. Orchestration Explanation

The tool invocation was orchestrated by the
VS Code Copilot Host.

The host's LLM interpreted the user request,
selected the MCP tool, and invoked it through
the MCP client.

The Python MCP server only executed the
requested tool and returned its result.

No custom Python agent was responsible
for tool selection or orchestration.
