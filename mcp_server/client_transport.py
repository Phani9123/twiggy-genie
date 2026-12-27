"""MCP HTTP client factory; avoids inherited system proxy for local service paths."""
import httpx


def direct_httpx_client(headers=None, timeout=None, auth=None):
    return httpx.AsyncClient(
        headers=headers, timeout=timeout or httpx.Timeout(30, read=300),
        auth=auth, follow_redirects=True, trust_env=False,
    )
