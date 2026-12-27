
import httpx

from mcp_server.auth import (
    API_BASE_URL,
    current_token,
)


async def api_request(
    method: str,
    path: str,
    params: dict | None = None,
    body: dict | None = None,
):
    token = current_token.get()

    if not token:
        raise RuntimeError("Authentication required")

    headers = {
        "Authorization": f"Bearer {token}",
    }

    if params:
        params = {
            key: value
            for key, value in params.items()
            if value is not None
        }

    try:
        async with httpx.AsyncClient(timeout=30, trust_env=False) as client:
            response = await client.request(
                method=method,
                url=f"{API_BASE_URL}{path}",
                headers=headers,
                params=params,
                json=body,
            )

    except httpx.RequestError:
        return {
            "success": False,
            "error": "Commerce API unavailable",
        }

    try:
        data = response.json()
    except ValueError:
        data = {"detail": "Invalid API response"}

    if response.is_error:
        return {
            "success": False,
            "status_code": response.status_code,
            "error": data.get("detail", data),
        }

    if not isinstance(data, dict):
        return {"success": False, "error": "Unexpected commerce response"}
    return {"success": True, **data}
