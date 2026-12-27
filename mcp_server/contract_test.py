"""Offline output schema and identifier checks: no real DB or Gemini."""
import asyncio
from unittest.mock import patch

import jsonschema
from mcp_server.server import mcp


async def check_contract():
    tools = {tool.name: tool for tool in await mcp.list_tools()}
    assert len(tools) == 8
    assert all(tool.outputSchema for tool in tools.values())
    assert "confirmation_id" in tools["place_order"].inputSchema["required"]
    assert "confirmation_id" in tools["preview_order"].outputSchema["properties"]

    async def fake_api(method, path, **kwargs):
        if path.endswith("/preview"):
            return {"success": True, "status":"AWAITING_CONFIRMATION",
                    "confirmation_id": "mock-confirmation", "total": 100}
        return {"success": False, "status_code": 400, "error": "Mock refusal"}

    with patch("mcp_server.server.api_request", fake_api):
        _, result = await mcp.call_tool("preview_order", {})
        assert result["confirmation_id"] == "mock-confirmation"
        jsonschema.validate(result, tools["preview_order"].outputSchema)
        _, result = await mcp.call_tool("view_cart", {})
        assert result["success"] is False
        jsonschema.validate(result, tools["view_cart"].outputSchema)


def test_contract():
    asyncio.run(check_contract())


if __name__ == "__main__":
    test_contract()
    print("PASS: All eight typed tool outputs; confirmation ID input/output; structured errors")
