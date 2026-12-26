
import os

import httpx
from dotenv import load_dotenv


load_dotenv(encoding="utf-8-sig")

BASE_URL = (
    "https://generativelanguage.googleapis.com/v1beta"
)


class GeminiError(RuntimeError):
    pass


class GeminiClient:

    def __init__(self):
        self.api_key = os.getenv(
            "GEMINI_API_KEY", ""
        ).strip()

        self.model = os.getenv(
            "GEMINI_MODEL", ""
        ).strip()

        if not self.api_key:
            raise GeminiError(
                "GEMINI_API_KEY is missing"
            )

        self.headers = {
            "x-goog-api-key": self.api_key,
            "Content-Type": "application/json",
        }

    async def list_models(self):

        models = []
        page_token = None

        async with httpx.AsyncClient(
            timeout=30
        ) as client:

            while True:

                params = {"pageSize": 100}

                if page_token:
                    params["pageToken"] = page_token

                response = await client.get(
                    f"{BASE_URL}/models",
                    headers=self.headers,
                    params=params,
                )

                if response.is_error:
                    raise GeminiError(
                        "Model discovery failed: "
                        f"HTTP {response.status_code}"
                    )

                data = response.json()

                for model in data.get("models", []):

                    methods = model.get(
                        "supportedGenerationMethods",
                        [],
                    )

                    if "generateContent" in methods:
                        models.append(model["name"])

                page_token = data.get("nextPageToken")

                if not page_token:
                    break

        return models

    async def generate(
        self,
        contents: list,
        system_prompt: str = "",
        tools: list | None = None,
    ):

        if not self.model:
            raise GeminiError(
                "GEMINI_MODEL is missing"
            )

        model = self.model.removeprefix("models/")

        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": 0.2,
                "maxOutputTokens": 2048,
            },
        }

        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [
                    {"text": system_prompt}
                ]
            }

        if tools:
            payload["tools"] = tools

            payload["toolConfig"] = {
                "functionCallingConfig": {
                    "mode": "AUTO"
                }
            }

        async with httpx.AsyncClient(
            timeout=60
        ) as client:

            response = await client.post(
                f"{BASE_URL}/models/"
                f"{model}:generateContent",
                headers=self.headers,
                json=payload,
            )

        if response.is_error:

            try:
                error = response.json().get(
                    "error", {}
                )

                message = error.get(
                    "message", "Unknown error"
                )

            except ValueError:
                message = "Invalid API response"

            message = message.replace(
                self.api_key, "[REDACTED]"
            )

            raise GeminiError(
                f"Gemini HTTP {response.status_code}: "
                f"{message}"
            )

        return response.json()
