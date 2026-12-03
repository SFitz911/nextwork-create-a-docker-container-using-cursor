"""Natural language -> Docker, through the Docker MCP server.
A small local model (Ollama) picks the MCP tool and arguments; this script forwards the call to the MCP server
and returns the result, the same loop Cursor runs when you chat with an MCP server connected."""
import asyncio, json, os, sys
import ollama
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

MODEL = os.environ.get("MODEL", "qwen2.5:1.5b")
SERVER = StdioServerParameters(command="uv", args=["run", "--python", "3.12", "--exclude-newer", "2025-01-15",
                                                  "--with", "docker-mcp", "docker-mcp"])


async def chat(prompt, max_steps=4):
    async with stdio_client(SERVER) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [{"type": "function", "function": {"name": t.name, "description": t.description or "",
                                                         "parameters": t.inputSchema}} for t in (await s.list_tools()).tools]
            msgs = [{"role": "system", "content": "You control Docker only through the provided tools. Call a tool to act; never invent results."},
                    {"role": "user", "content": prompt}]
            for _ in range(max_steps):
                resp = ollama.chat(model=MODEL, messages=msgs, tools=tools, options={"temperature": 0})
                msg = resp["message"]
                msgs.append(msg)
                calls = msg.get("tool_calls") or []
                if not calls:
                    print("assistant>", msg["content"]); return msgs
                for c in calls:
                    name, args = c["function"]["name"], c["function"]["arguments"]
                    print(f"tool call> {name} {json.dumps(args)}")
                    res = await s.call_tool(name, args)
                    text = "\n".join(getattr(x, "text", "") for x in res.content)
                    print("tool result>", text.strip()[:600])
                    msgs.append({"role": "tool", "content": text, "name": name})
            return msgs

if __name__ == "__main__":
    asyncio.run(chat(" ".join(sys.argv[1:])))
