# SysML Requirements Explorer — MCP Server

A small Python-based **Model Context Protocol (MCP) server** that exposes system-model requirements to an AI host through a single read-only tool.

The project demonstrates how an AI application (such as VS Code with an MCP-compatible agent) can request structured requirements data from an external Python service instead of having that data hard-coded into the AI conversation.

## 1. Project Overview

The server is named **SysML Requirements Explorer** and currently works with a prepared in-memory sample model:

- **Model ID:** `EV-001`
- **REQ-001 — Fast Charging:** The vehicle should support fast charging.
- **REQ-002 — Battery Monitoring:** The system should monitor battery status.

The server exposes one MCP tool:

```text
get_model_requirements(model_id: str)
```

When the AI host calls this tool with `EV-001`, the server returns the model's requirements as structured data. If the model ID is invalid or does not exist, the server returns an error result.

> **Scope note:** The current implementation uses a small in-memory Python dictionary as sample data. It does not yet parse `.sysml` files, connect to a SysML v2 repository/API, or modify a model. It is a read-only MCP integration exercise.

## 2. How It Works

```text
User asks a question
        |
        v
AI Host (for example, VS Code Agent)
        |
        v
MCP Client
        |
        | MCP request: get_model_requirements(model_id="EV-001")
        v
Python MCP Server (server.py)
        |
        v
Domain function (domain.py)
        |
        +--> Validate model_id using ModelQuery (schemas.py)
        |
        +--> Search PROJECT_MODELS
        |
        +--> Validate requirement records
        |
        v
Structured result returned to the MCP Client
        |
        v
AI Host explains the result to the user
```

### Main components

- **MCP Host:** The AI-enabled application that the user interacts with.
- **MCP Client:** The component inside the host that communicates with the MCP server.
- **MCP Server:** This Python application. It publishes the `get_model_requirements` tool.
- **Domain layer:** Contains the sample model data and retrieval logic.
- **Pydantic schemas:** Validate the input and structure the returned data.

## 3. Repository Structure

```text
.
├── server.py                 # Creates the MCP server and registers its tool
├── domain.py                 # Sample model data and retrieval/business logic
├── schemas.py                # Pydantic input/output data models
├── requirements.txt          # Python dependencies
├── .mcp.json                 # VS Code MCP server configuration
├── mcp_inspector.txt         # MCP Inspector launch command
└── tests/
    └── test_domain.py        # Unit tests for the domain logic
```

## 4. The MCP Tool

The tool is registered in `server.py`:

```python
@mcp.tool()
def get_model_requirements(model_id: str) -> dict:
    """
    Retrieve the requirements of a system model using its ID.
    """
    return retrieve_model_requirements(model_id)
```

The `@mcp.tool()` decorator exposes the Python function as an MCP tool. The host can discover the tool and call it with a `model_id` argument.

The server delegates the actual work to `domain.py`. This separation keeps the MCP interface separate from the application's retrieval logic.

## 5. Input Validation and Data Models

The project uses **Pydantic** in `schemas.py`.

- `ModelQuery` represents the input model ID.
- The `clean_model_id` validator removes leading and trailing whitespace.
- `min_length=1` rejects an empty model ID.
- `Requirement` defines the structure of one requirement: `id`, `name`, and `description`.
- `ModelRequirements` defines the response structure: a model ID and a list of requirements.

In `domain.py`, invalid input is caught as a Pydantic `ValidationError` and returned as an error result. A valid ID is then looked up in `PROJECT_MODELS`. If it exists, each requirement record is validated before the result is serialized with `model_dump()`.

## 6. Example Tool Calls

### Existing model

Input:

```json
{
  "model_id": "EV-001"
}
```

Expected result:

```json
{
  "model_id": "EV-001",
  "requirements": [
    {
      "id": "REQ-001",
      "name": "Fast Charging",
      "description": "The vehicle should support fast charging."
    },
    {
      "id": "REQ-002",
      "name": "Battery Monitoring",
      "description": "The system should monitor battery status."
    }
  ]
}
```

### Unknown model

Input:

```json
{
  "model_id": "EV-999"
}
```

The domain function returns an error indicating that the model was not found.

### Invalid model ID

An empty or whitespace-only ID is rejected by input validation and returns an `Invalid model_id` error.

## 7. Setup

The commands below assume Python is installed and that you are running them from the project root.

### 1. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, you can use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The repository pins the MCP Python SDK to `mcp==2.3.0` and includes Pydantic and pytest.

## 8. Run the MCP Server

From the project root, with the virtual environment activated:

```bash
python server.py
```

The server is configured to communicate with an MCP host over **stdio** through the local server process. When VS Code launches the server using the configuration below, it starts the Python process and communicates with it through standard input/output.

Do not add ordinary `print()` debugging messages to stdout in an stdio MCP server, because stdout is used for protocol communication. Use stderr or a logger for diagnostics.

## 9. Test with MCP Inspector

The repository includes this command in `mcp_inspector.txt`:

```bash
npx @modelcontextprotocol/inspector@latest python server.py
```

Run it from the project root. MCP Inspector provides a UI for connecting to the local server, discovering the available tool, inspecting its input schema, and calling it manually.

Try these cases:

1. `EV-001` — should return two requirements.
2. `EV-999` — should return a model-not-found error.
3. An empty or whitespace-only ID — should return an invalid-input error.

## 10. Connect to VS Code

The `.mcp.json` file defines a local stdio server configuration. The current file contains an **absolute Windows path** from the original development machine. Update the Python executable and `server.py` paths to match your own project location before using it on another machine.

Example configuration (replace the paths with your own):

```json
{
  "mcpServers": {
    "sysml-requirements": {
      "type": "stdio",
      "command": "C:\\path\\to\\project\\.venv\\Scripts\\python.exe",
      "args": [
        "C:\\path\\to\\project\\server.py"
      ],
      "tools": [
        "get_model_requirements"
      ]
    }
  }
}
```

After configuring the server in the MCP-compatible VS Code experience:

1. Open the project workspace.
2. Make sure the MCP server is enabled for the active agent/session.
3. Review and trust the local server only if you understand the code and permissions.
4. Confirm that `get_model_requirements` appears in the available tools.
5. Ask the agent to retrieve requirements for `EV-001`.
6. Inspect the tool-call trace and confirm that the returned values match the sample data.

Example request to the agent:

> Use the `get_model_requirements` MCP tool to retrieve the requirements for model `EV-001`. Summarize each requirement by ID, name, and description. Do not modify any project files or model data.

The exact VS Code configuration location and UI can vary by VS Code version and by the active agent harness. Use the configuration format supported by your installed setup.

## 11. Run Unit Tests

The tests cover the domain logic:

- Retrieving an existing model.
- Handling a model ID that does not exist.
- Rejecting empty and whitespace-only IDs.
- Checking that a requirement with a missing required field fails Pydantic validation.

Run:

```bash
pytest -v
```

The tests in `tests/test_domain.py` test the Python domain functions and schemas directly; they do not replace an end-to-end test through VS Code or MCP Inspector.

## 12. Current Limitations and Possible Next Steps

### Current limitations

- The model data is stored in a hard-coded Python dictionary.
- Only one model ID (`EV-001`) is currently included.
- Only one MCP tool is exposed.
- The implementation retrieves requirements; it does not create, update, or delete them.
- There is no integration yet with a real SysML v2 parser, repository, or modeling environment.
- The `.mcp.json` configuration contains machine-specific absolute paths that must be changed on another computer.

### Possible extensions

1. Load model and requirement data from JSON or a database instead of an in-memory dictionary.
2. Connect the domain layer to a real SysML v2 repository or API.
3. Add read-only tools for retrieving model elements, relationships, and requirement traceability.
4. Add stronger domain-level validation, such as checking whether a requirement belongs to the requested model.
5. Add integration tests that launch the MCP server and verify tool discovery and invocation.
6. If write operations are introduced later, add authorization checks, explicit user approval, audit logging, and server-side validation before allowing changes.

## 13. Technologies Used

- **Python** — server implementation.
- **MCP Python SDK (`mcp==2.3.0`)** — MCP server and tool registration.
- **Pydantic** — input and data validation.
- **pytest** — unit testing.
- **MCP Inspector** — local MCP server inspection and manual tool testing.
- **Visual Studio Code** — MCP host integration.

---

**Project purpose:** Demonstrate a clean, testable, read-only MCP integration that makes structured system requirements available to an AI host through a clearly defined tool.
