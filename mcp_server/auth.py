
import os
from contextvars import ContextVar

import httpx
from dotenv import load_dotenv
from starlette.responses import JSONResponse

load_dotenv(encoding="utf-8-sig")

API_BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000",
).rstrip("/")

current_token: ContextVar[str | None] = ContextVar(
    "current_token",
    default=None,
)


class BearerAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():
            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await response(scope, receive, send)
            return

        token = token.strip()

        try:
            async with httpx.AsyncClient(timeout=15, trust_env=False) as client:
                result = await client.get(
                    f"{API_BASE_URL}/api/profile",
                    headers={
                        "Authorization": f"Bearer {token}"
                    },
                )

        except httpx.RequestError:
            response = JSONResponse(
                {"detail": "Commerce API unavailable"},
                status_code=503,
            )
            await response(scope, receive, send)
            return

        if result.status_code != 200:
            status = (
                401 if result.status_code in (401, 403)
                else 503
            )

            response = JSONResponse(
                {"detail": "Authentication failed"},
                status_code=status,
            )
            await response(scope, receive, send)
            return

        context = current_token.set(token)

        try:
            await self.app(scope, receive, send)
        finally:
            current_token.reset(context)
