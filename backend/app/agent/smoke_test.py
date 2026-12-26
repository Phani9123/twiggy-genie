
import asyncio
import json

from backend.app.agent.gemini import GeminiClient


async def main():

    client = GeminiClient()

    print("Testing Gemini model:", client.model)

    response = await client.generate(
        contents=[
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Reply with exactly: "
                            "Twiggy Genie is ready."
                        )
                    }
                ],
            }
        ],
        system_prompt=(
            "You are a concise food ordering assistant."
        ),
    )

    candidates = response.get("candidates", [])

    if not candidates:
        raise RuntimeError(
            "Gemini returned no candidates"
        )

    parts = candidates[0].get(
        "content", {}
    ).get("parts", [])

    text = " ".join(
        part["text"]
        for part in parts
        if "text" in part
        and not part.get("thought", False)
    )

    assert text.strip(), "Empty Gemini response"

    print("Response:", text)

    print(
        "Usage:",
        json.dumps(
            response.get("usageMetadata", {}),
            indent=2,
        ),
    )

    print("PASS: Gemini text generation")

    tools = [
        {
            "functionDeclarations": [
                {
                    "name": "search_restaurants",
                    "description": (
                        "Find suitable restaurants "
                        "and dishes."
                    ),
                    "parameters": {
                        "type": "OBJECT",
                        "properties": {
                            "max_price": {
                                "type": "INTEGER"
                            },
                            "veg_only": {
                                "type": "BOOLEAN"
                            },
                        },
                        "required": [
                            "max_price",
                            "veg_only",
                        ],
                    },
                }
            ]
        }
    ]

    response = await client.generate(
        contents=[
            {
                "role": "user",
                "parts": [
                    {
                        "text": (
                            "Find vegetarian food "
                            "under 300 rupees."
                        )
                    }
                ],
            }
        ],
        system_prompt=(
            "Always use the search_restaurants "
            "tool when the user requests food. "
            "Do not invent restaurant information."
        ),
        tools=tools,
    )

    candidates = response.get("candidates", [])

    if not candidates:
        raise RuntimeError(
            "No tool-calling candidate returned"
        )

    parts = candidates[0].get(
        "content", {}
    ).get("parts", [])

    calls = [
        part["functionCall"]
        for part in parts
        if "functionCall" in part
    ]

    assert calls, "No function call generated"

    call = calls[0]

    assert call["name"] == "search_restaurants"

    assert call["args"]["max_price"] == 300

    assert call["args"]["veg_only"] is True

    print(
        "Function call:",
        json.dumps(call, indent=2),
    )

    print("PASS: Gemini function calling")

    print("\nALL GEMINI SMOKE TESTS PASSED")


if __name__ == "__main__":
    asyncio.run(main())
