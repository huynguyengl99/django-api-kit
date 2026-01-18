"""
CORS middleware for django_api_kit.
"""

from collections.abc import Sequence
from typing import Any

from .base import ASGIApp, ASGIReceive, ASGISend, BaseMiddleware


class CORSMiddleware(BaseMiddleware):
    """
    Cross-Origin Resource Sharing (CORS) middleware.

    Handles preflight OPTIONS requests and adds CORS headers to responses.

    Usage:
        from django_api_kit.middleware import CORSMiddleware

        app = CORSMiddleware(
            app,
            allow_origins=["https://example.com"],
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "Authorization"],
            allow_credentials=True,
            max_age=86400,
        )
    """

    def __init__(
        self,
        app: ASGIApp,
        allow_origins: Sequence[str] | None = None,
        allow_methods: Sequence[str] | None = None,
        allow_headers: Sequence[str] | None = None,
        expose_headers: Sequence[str] | None = None,
        allow_credentials: bool = False,
        max_age: int = 600,
    ):
        super().__init__(app)
        self.allow_origins = list(allow_origins) if allow_origins else ["*"]
        self.allow_methods = list(allow_methods) if allow_methods else [
            "GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"
        ]
        self.allow_headers = list(allow_headers) if allow_headers else ["*"]
        self.expose_headers = list(expose_headers) if expose_headers else []
        self.allow_credentials = allow_credentials
        self.max_age = max_age

        # Pre-compute header values
        self._allow_methods_str = ", ".join(self.allow_methods)
        self._allow_headers_str = ", ".join(self.allow_headers)
        self._expose_headers_str = ", ".join(self.expose_headers)
        self._allow_all_origins = "*" in self.allow_origins

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: ASGIReceive,
        send: ASGISend,
    ) -> None:
        """Process request and add CORS headers."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method = scope.get("method", "GET")
        headers = dict(scope.get("headers", []))
        origin = headers.get(b"origin", b"").decode()

        # Check if origin is allowed
        if not self._is_origin_allowed(origin):
            await self.app(scope, receive, send)
            return

        # Handle preflight OPTIONS request
        if method == "OPTIONS":
            await self._send_preflight_response(send, origin)
            return

        # Wrap send to add CORS headers to response
        async def send_with_cors(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                headers.extend(self._get_cors_headers(origin))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_cors)

    def _is_origin_allowed(self, origin: str) -> bool:
        """Check if origin is in the allowed list."""
        if not origin:
            return True  # Same-origin request
        if self._allow_all_origins:
            return True
        return origin in self.allow_origins

    def _get_cors_headers(self, origin: str) -> list[tuple[bytes, bytes]]:
        """Get CORS headers for a response."""
        headers: list[tuple[bytes, bytes]] = []

        # Access-Control-Allow-Origin
        if self._allow_all_origins and not self.allow_credentials:
            headers.append((b"access-control-allow-origin", b"*"))
        elif origin:
            headers.append((b"access-control-allow-origin", origin.encode()))

        # Access-Control-Allow-Credentials
        if self.allow_credentials:
            headers.append((b"access-control-allow-credentials", b"true"))

        # Access-Control-Expose-Headers
        if self._expose_headers_str:
            headers.append((
                b"access-control-expose-headers",
                self._expose_headers_str.encode(),
            ))

        # Vary header for caching
        headers.append((b"vary", b"Origin"))

        return headers

    async def _send_preflight_response(
        self,
        send: ASGISend,
        origin: str,
    ) -> None:
        """Send preflight OPTIONS response."""
        headers = self._get_cors_headers(origin)

        # Add preflight-specific headers
        headers.extend([
            (b"access-control-allow-methods", self._allow_methods_str.encode()),
            (b"access-control-allow-headers", self._allow_headers_str.encode()),
            (b"access-control-max-age", str(self.max_age).encode()),
            (b"content-length", b"0"),
        ])

        await send({
            "type": "http.response.start",
            "status": 204,
            "headers": headers,
        })
        await send({
            "type": "http.response.body",
            "body": b"",
        })
