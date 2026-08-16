"""MCP client used by the Flask/LangChain host to call the local MCP server."""

import asyncio
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ALLOWED_TOOLS = {"customer_lookup", "search_knowledge_base"}
SERVER_PATH = Path(__file__).with_name("mcp_server.py")


async def _call(tool_name: str, arguments: dict[str, str]) -> str:
    if tool_name not in ALLOWED_TOOLS:
        raise ValueError(f"Tool '{tool_name}' is not allowed.")
    server_params = StdioServerParameters(command=sys.executable, args=[str(SERVER_PATH)])
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            if result.isError:
                raise RuntimeError("The MCP server could not complete the tool request.")
            text = [content.text for content in result.content if hasattr(content, "text")]
            return "\n".join(text)


def call_mcp_tool(tool_name: str, arguments: dict[str, str]) -> str:
    """Synchronously invoke an allow-listed tool through the MCP client/server boundary."""
    return asyncio.run(_call(tool_name, arguments))
