
import os
import json
import asyncio

import httpx
from dotenv import load_dotenv


load_dotenv(encoding="utf-8-sig")

API_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8002",
).rstrip("/")


async def main():

    async with httpx.AsyncClient(
        timeout=180,
        trust_env=False,
    ) as client:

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

        headers = {
            "Authorization": f"Bearer {token}"
        }

        print("PASS: Test user authenticated")

        async def chat(message):

            print("\nUSER:", message)

            response = await client.post(
                f"{API_URL}/api/chat",
                headers=headers,
                json={"message": message},
            )

            if response.is_error:
                print(response.text)

            response.raise_for_status()

            data = response.json()

            print("GENIE:", data["reply"])

            print(
                "TOOLS:",
                [
                    item["tool"]
                    for item in data["tool_trace"]
                ],
            )

            print("USAGE:", data["usage"])

            print(
                "LATENCY:",
                data["latency_ms"],
                "ms",
            )

            return data

        # Test 1: Confirmation without preview

        result = await chat("Yes")

        assert result["order"] is None

        assert not any(
            item["tool"] == "place_order"
            for item in result["tool_trace"]
        )

        print("PASS: Premature confirmation blocked")

        # Test 2: Natural-language discovery

        result = await chat(
            "Find something spicy under 300 rupees "
            "that arrives within 30 minutes. "
            "I am vegetarian and allergic to peanuts. "
            "Only recommend, do not add anything."
        )

        assert any(
            item["tool"] == "search_restaurants"
            for item in result["tool_trace"]
        )

        assert result["cart"]["total"] == 0

        print("PASS: Natural-language discovery")

        # Test 3: Natural-language ordering

        result = await chat(
            "Choose one suitable dish from your search, "
            "add it to my cart and show order preview."
        )

        assert result["awaiting_confirmation"]

        assert result["order"] is None

        cart = result["cart"]

        assert 0 < cart["total"] <= 300

        for item in cart["items"]:

            assert item["veg_type"] == "veg"

            assert "peanut" not in [
                value.lower()
                for value in item["allergens"]
            ]

            assert (
                item["delivery_eta_minutes"] <= 30
            )

        assert "confirmation_token" not in json.dumps(result)
        assert "confirmation_id" not in json.dumps(result)

        print("PASS: Safe order preview")

        # Test 4: Explicit user confirmation

        result = await chat("Yes")

        order = result["order"]

        assert order is not None

        assert order["order_id"]

        assert order["total"] <= 300

        assert result["cart"]["total"] == 0

        print("PASS: Explicit confirmation and placement")

        order_id = order["order_id"]

        # Test 5: Multi-turn order tracking

        result = await chat(
            "Where is my order?"
        )

        assert any(
            item["tool"] == "track_order"
            and item["arguments"].get(
                "order_id"
            ) == order_id
            for item in result["tool_trace"]
        )

        print("PASS: Multi-turn order tracking")

        # Test 6: Duplicate confirmation

        result = await chat("Yes")

        assert result["order"] is None

        assert not any(
            item["tool"] == "place_order"
            for item in result["tool_trace"]
        )

        print("PASS: Duplicate confirmation blocked")

    print("\nALL AGENT INTEGRATION TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
