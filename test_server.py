import asyncio
from mcp import Client
from mcp.shared.exceptions import MCPError
from server import mcp


async def main():
    async with Client(mcp) as client:
        # 1. Print the auto-generated JSON schema
        tools = await client.list_tools()
        print("=== 1. TOOL SCHEMA ===")
        print(tools.tools[0].model_dump_json(indent=2))

        # 2. Test valid input (reading sample.sysml)
        res = await client.call_tool("read_sysml_model", {"filename": "sample.sysml"})
        print("\n=== 2. VALID OUTPUT (sample.sysml) ===")
        print(res.content[0].text)

        # 3. Test security block (trying to read ../server.py)
        print("\n=== 3. SECURITY CHECK (../server.py) ===")
        try:
            err_res = await client.call_tool("read_sysml_model", {"filename": "../server.py"})
            print("Blocked as expected (isError=" + str(err_res.is_error) + "):", err_res.content[0].text)
        except MCPError as e:
            print("Blocked as expected:", e)


if __name__ == "__main__":
    asyncio.run(main())