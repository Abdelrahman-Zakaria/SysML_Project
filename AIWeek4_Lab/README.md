# AI Week 4 Lab: Local MCP and VS Code

This lab exposes one read-only, deterministic tool for inspecting declaration
lines in a SysML v2 file. The server uses the official MCP Python SDK and the
local `stdio` transport. It does not call a model or modify project files.

## Requirements

- Python 3.11 or newer (the checked-in virtual environment currently uses
  Python 3.13.9).
- Node.js and `npx` to launch MCP Inspector.
- VS Code with MCP server support enabled.

## Install and start the server

Open a terminal in `AIWeek4_Lab` and run:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe Server.py
```

The last command starts the server on standard input/output and remains open
until its client disconnects. Stop it with `Ctrl+C` when running it directly.
Use the same Python environment to launch the server in MCP Inspector or VS
Code. The committed requirements pin the SDK and its dependencies; no provider
token is needed.

## Tool contract

The server advertises one tool:

| Name                         | Input                                                                          | Result                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- |
| `inspect_sysml_declarations` | `relative_path`: string path to a `.sysml` file relative to this lab directory | JSON object containing the lab-relative file path, declaration count, and ordered `{line, kind, name}` entries |

The tool reads only files whose resolved paths remain inside `AIWeek4_Lab` and
whose extension is `.sysml`. It reports an access, file-type, or missing-file
error for rejected paths. It does not write files or modify a model.

The implementation is a deliberately small line-based extractor, not a full
SysML parser. It recognizes lines beginning with `package`, `part def`,
`port def`, `action def`, or `requirement def`; it does not validate SysML
syntax or guarantee that every valid declaration form is recognized.

## Inspect with MCP Inspector

From this directory, launch the Inspector with the local virtual environment:

```powershell
npx -y @modelcontextprotocol/inspector .\.venv\Scripts\python.exe .\Server.py
```

Open the Inspector URL printed in the terminal. Connect to the server, open its
Tools view, and confirm that `inspect_sysml_declarations` is listed with a
string `relative_path` input. Call it with:

```text
fixtures/elevator_stub.sysml
```

Expected result:

```json
{
  "file": "fixtures/elevator_stub.sysml",
  "declaration_count": 5,
  "declarations": [
    { "line": 1, "kind": "package", "name": "SmartElevatorSystem" },
    { "line": 2, "kind": "port def", "name": "DoorCommandPort" },
    { "line": 3, "kind": "part def", "name": "CabinController" },
    { "line": 6, "kind": "action def", "name": "MoveToFloor" },
    { "line": 7, "kind": "requirement def", "name": "MaxDoorCloseTime" }
  ]
}
```

Also try `../examples/elevator/SmartElevatorSystemMain.sysml` and confirm the
server returns an access denial. Record the Inspector version, date, tool
schema, successful result, and denied-path result in the completion record
below. Do not describe expected results as observed evidence until you have run
the Inspector.

## Configure and invoke from VS Code

**Note:** Open the `AIWeek4_Lab` project folder itself as the main VS Code
workspace. This makes the inline codelens appear above
`"sysml-model-inspector"` in `.vscode/mcp.json`, where you can start the MCP
server.

1. If the Python environment does not exist yet, complete the installation
   steps above first. The `.vscode/mcp.json` configuration starts the local
   `.venv` Python executable and `Server.py` over `stdio`.
2. In Copilot Chat, submit this prompt:

   ```text
   Call the inspect_sysml_declarations tool from the sysml-model-inspector MCP server on fixtures/elevator_stub.sysml and list each declaration with its line number.
   ```

Trust the local server when VS Code prompts you, inspect the offered tool, and
invoke it with the synthetic path `fixtures/elevator_stub.sysml`. Confirm the
result matches the Inspector output. VS Code's approval prompt behavior can
vary with its version and settings: record whether a prompt appeared and what
it authorized. The tool is read-only and requires no provider credential.

This call is orchestrated by the VS Code host and its MCP client, which starts
this Python MCP server.

## Completion record

Fill this in after performing both interactive checks. Keep screenshots or
Inspector/VS Code logs with the lab if the course requires attached evidence.

| Check         | Evidence to record                                                                                  |
| ------------- | --------------------------------------------------------------------------------------------------- |
| Inspector     | Version/date, advertised schema, successful fixture result, and denied-path result                  |
| VS Code       | Version/date, workspace folder, tool invocation and result, and whether an approval prompt appeared |
| Orchestration | VS Code host/MCP client started the local server                                                    |

![alt text](image.png)
![alt text](image-1.png)
![alt text](image-2.png)
![alt text](image-3.png)
