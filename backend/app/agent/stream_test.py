
import asyncio
import json
import time

import httpx


API_URL = "http://127.0.0.1:8002"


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
            "Authorization": f"Bearer {token}",
        }

        events = []
        started = time.perf_counter()

        async with client.stream(
            "POST",
            f"{API_URL}/api/chat/stream",
            headers=headers,
            json={
                "message": (
                    "Find spicy vegetarian food under 300 "
                    "within 30 minutes. Only recommend."
                ),
            },
        ) as stream:

            stream.raise_for_status()

            async for line in stream.aiter_lines():

                if not line.strip():
                    continue

                event = json.loads(line)
                event_type = event["type"]

                events.append(event_type)

                elapsed = round(
                    time.perf_counter() - started,
                    2,
                )

                print(
                    f"[{elapsed}s] {event_type}",
                    event.get("tool", ""),
                    flush=True,
                )

                if event_type == "error":
                    raise RuntimeError(event["message"])

                if event_type == "final":
                    result = event["data"]

                    print("\nGENIE:", result["reply"])

                    assert result["cart"]["total"] == 0
                    assert result["order"] is None

        assert "start" in events
        assert "tool_start" in events
        assert "tool_result" in events
        assert "final" in events

        assert events.index("tool_result") < events.index("final")

        print("\nALL STREAMING TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
