
import asyncio
import json
import os

import httpx

from dotenv import load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp_server.client_transport import direct_httpx_client

load_dotenv(encoding="utf-8-sig")

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

MCP_URL = os.getenv(
    "MCP_BASE_URL",
    "http://127.0.0.1:8001/mcp",
)

EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


async def call(session, name, arguments=None):

    result = await session.call_tool(
        name,
        arguments or {},
    )

    if result.isError:
        raise RuntimeError(
            f"{name} failed: {result.content}"
        )

    data = getattr(result, "structuredContent", None)

    if not data:
        for content in result.content:
            if content.type == "text":
                try:
                    data = json.loads(content.text)
                    break
                except ValueError:
                    continue

    if isinstance(data, dict) and "result" in data:
        data = data["result"]

    if not isinstance(data, dict):
        raise RuntimeError(
            f"Unexpected tool response: {data}"
        )

    return data


async def main():

    async with httpx.AsyncClient(timeout=30, trust_env=False) as client:

        response = await client.post(
            f"{API_URL}/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanut"],
                "city": "Bengaluru",
                "budget": 500,
            },
        )

        response.raise_for_status()
        token = response.json()["token"]

        unauthorized = await client.post(
            MCP_URL,
            json={},
        )

        assert unauthorized.status_code == 401

        print("PASS: Missing bearer token rejected")

        invalid = await client.post(
            MCP_URL,
            headers={
                "Authorization": "Bearer invalid-token"
            },
            json={},
        )

        assert invalid.status_code == 401, (
    	    f"Expected 401, received {invalid.status_code}: "
            f"{invalid.text}"
        )

        print("PASS: Invalid bearer token rejected")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with streamablehttp_client(
        MCP_URL,
        headers=headers,
        httpx_client_factory=direct_httpx_client,
    ) as (read, write, _):

        async with ClientSession(read, write) as session:

            await session.initialize()

            print("PASS: MCP initialization")

            tools = await session.list_tools()

            names = {
                tool.name for tool in tools.tools
            }

            assert names == EXPECTED_TOOLS
            assert all(tool.outputSchema for tool in tools.tools)
            print("PASS: All eight typed output schemas published")

            print("PASS: All eight required tools discovered")

            search = await call(
                session,
                "search_restaurants",
                {
                    "max_price": 300,
                    "max_eta": 30,
                    "min_spice": 4,
                    "veg_only": True,
                },
            )

            assert search["count"] > 0

            print(
                "PASS: Restaurant search:",
                search["count"],
                "matches",
            )

            menu = await call(
                session,
                "get_menu",
                {"restaurant_id": "R001"},
            )

            assert any(
                dish["id"] == "D0001"
                for dish in menu["dishes"]
            )

            print("PASS: Original dataset dish found")

            cart = await call(
                session,
                "add_to_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 1,
                },
            )

            assert cart["total"] == 343

            print("PASS: Add to cart, total INR 343")

            rejected = await call(
                session,
                "add_to_cart",
                {
                    "dish_id": "D0001",
                    "quantity": 1,
                },
            )

            assert rejected.get("success") is False

            print("PASS: Budget violation blocked")

            cart = await call(session, "view_cart")

            assert cart["total"] == 343

            print("PASS: Cart integrity preserved")

            preview = await call(
                session,
                "preview_order",
            )

            assert (
                preview["status"]
                == "AWAITING_CONFIRMATION"
            )

            confirmation = preview["confirmation_id"]

            print("PASS: Order preview generated")

            rejected = await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation,
                    "confirmed": False,
                },
            )

            assert rejected.get("success") is False

            print("PASS: Unconfirmed order blocked")

            order = await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation,
                    "confirmed": True,
                },
            )

            assert order["total"] == 343

            order_id = order["order_id"]

            print("PASS: Confirmed order placed")

            tracking = await call(
                session,
                "track_order",
                {"order_id": order_id},
            )

            assert tracking["order_id"] == order_id

            print(
                "PASS: Order tracking:",
                tracking["status"],
            )

            cancelled = await call(
                session,
                "cancel_order",
                {"order_id": order_id},
            )

            assert cancelled["status"] == "CANCELLED"

            print("PASS: Order cancellation")

            duplicate = await call(
                session,
                "place_order",
                {
                    "confirmation_id": confirmation,
                    "confirmed": True,
                },
            )

            assert duplicate.get("success") is False

            print("PASS: Duplicate order blocked")

    print("\nALL MCP SMOKE TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
