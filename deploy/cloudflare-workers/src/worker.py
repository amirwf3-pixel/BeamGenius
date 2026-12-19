"""Cloudflare Workers adapter for the BeamGenius V1 web application.

This module is the Python Worker entrypoint. It wraps the existing FastAPI
application (``webapp.main``) with the official ``workers.asgi`` bridge and
serves the static frontend through the Workers ``ASSETS`` binding.

The adapter contains no engineering calculation logic, modifies no existing
application code, and changes no routes: ``/``, ``/app`` and ``/static/*``
are answered from the Cloudflare asset store, while ``/api/*`` plus FastAPI's
``/docs``, ``/redoc`` and ``/openapi.json`` are answered by the existing
FastAPI application exactly as they are behind local Uvicorn.
"""

from __future__ import annotations

from typing import Any

from workers import asgi

from webapp.main import app as fastapi_app


def _frontend_asset_path(path: str) -> str | None:
    """Map a frontend route to its asset path; None for API/other routes.

    The asset store root is ``webapp/static``, so ``/static/<name>`` maps to
    ``/<name>`` inside the store, and the two HTML shells are addressed by
    their file names to avoid depending on HTML-negotiation rules.
    """
    if path == "/":
        return "/index.html"
    if path == "/app":
        return "/app.html"
    if path.startswith("/static/"):
        return path[len("/static") :]
    return None


def _asset_headers(asset: Any, body: bytes) -> list[tuple[bytes, bytes]]:
    """Copy asset response headers for the ASGI response.

    ``content-length`` is dropped so the framework recomputes it, and
    ``content-encoding`` is dropped unless the body is still gzip-compressed
    (JavaScript ``fetch`` transparently decompresses response bodies while
    leaving the header in place).
    """
    raw_headers = getattr(asset, "headers", {})
    items = (
        raw_headers.items() if hasattr(raw_headers, "items") else dict(raw_headers)
    )
    headers: list[tuple[bytes, bytes]] = []
    for key, value in items:
        key_lower = str(key).lower()
        if key_lower == "content-length":
            continue
        if key_lower == "content-encoding" and not body.startswith(b"\x1f\x8b"):
            continue
        headers.append(
            (key_lower.encode("latin-1"), str(value).encode("latin-1"))
        )
    return headers


class StaticAssetsFrontend:
    """ASGI wrapper serving frontend paths from the Workers ASSETS binding.

    Non-frontend paths pass through untouched to the FastAPI application.
    """

    def __init__(self, app: Any) -> None:
        self._app = app

    async def __call__(self, scope: Any, receive: Any, send: Any) -> None:
        if scope.get("type") != "http":
            await self._app(scope, receive, send)
            return
        asset_path = _frontend_asset_path(str(scope.get("path", "")))
        env = scope.get("env")
        if asset_path is None or env is None:
            await self._app(scope, receive, send)
            return
        asset = await env.ASSETS.fetch(f"https://assets.local{asset_path}")
        body = await asset.bytes()
        await send(
            {
                "type": "http.response.start",
                "status": asset.status,
                "headers": _asset_headers(asset, body),
            }
        )
        await send({"type": "http.response.body", "body": body})


Default = asgi.entrypoint(StaticAssetsFrontend(fastapi_app))
