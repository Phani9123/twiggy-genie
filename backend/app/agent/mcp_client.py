
import json
import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp_server.client_transport import direct_httpx_client

load_dotenv(encoding="utf-8-sig")

MCP_URL = os.getenv(
    "MCP_BASE_URL",
    "http://127.0.0.1:8001/mcp",
)

ALLOWED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


@asynccontextmanager
async def connect_mcp(token: str):

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers,
        httpx_client_factory=direct_httpx_client,
    ) as (read, write, _):

        async with ClientSession(
            read, write
        ) as session:

            await session.initialize()

            yield session


async def execute_tool(
    session,
    name: str,
    arguments: dict,
):

    if name not in ALLOWED_TOOLS:
        return {
            "success": False,
            "error": "Unknown tool",
        }

    result = await session.call_tool(
        name,
        arguments,
    )

    if result.isError:
        return {
            "success": False,
            "error": "MCP tool execution failed",
        }

    data = getattr(
        result,
        "structuredContent",
        None,
    )

    if not data:
        for content in result.content:

            if content.type == "text":
                try:
                    data = json.loads(content.text)
                    break
                except ValueError:
                    continue

    if isinstance(data, dict):

        if "result" in data:
            return data["result"]

        return {key: value for key, value in data.items() if value is not None}

    return {
        "success": False,
        "error": "Unexpected MCP response",
    }


async def discover_tools(session):

    result = await session.list_tools()

    return [
        tool.name
        for tool in result.tools
        if tool.name in ALLOWED_TOOLS
    ]
