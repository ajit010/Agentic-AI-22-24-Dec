"""One connection helper shared by both clients."""
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = Path(__file__).with_name("06_mcp_server.py")


@asynccontextmanager
async def connect():
    if not SERVER.is_file():
        raise FileNotFoundError(SERVER.name)
    params = StdioServerParameters(command=sys.executable, args=[str(SERVER)])
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer, read_timeout_seconds=timedelta(seconds=20)) as session:
            await session.initialize()
            yield session


async def read_tool(session, name, arguments):
    response = await session.call_tool(name, arguments=arguments)
    if response.isError:
        return {"error": "MCP_TOOL_ERROR", "detail": response.content[0].text.split(" [type=")[0]}
    if not isinstance(response.structuredContent, dict):
        return {"error": "INVALID_TOOL_RESULT"}
    return response.structuredContent
