"""No-LLM check: connect to the Docker MCP server, list its tools, and confirm my-db is running."""
import asyncio
from mcp import ClientSession
from mcp.client.stdio import stdio_client
from nl_docker import SERVER

async def main():
    async with stdio_client(SERVER) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = sorted(t.name for t in (await s.list_tools()).tools)
            print("tools:", tools)
            assert {"create-container", "list-containers", "get-logs"} <= set(tools)
            res = await s.call_tool("list-containers", {})
            text = res.content[0].text
            print(text.strip())
            assert "my-db - running" in text
    print("DOCKER MCP OK")

asyncio.run(main())
