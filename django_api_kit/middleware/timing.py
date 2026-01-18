"""
Timing middleware for django_api_kit.
"""

import time
from typing import Any

from .base import ASGIApp, ASGIReceive, ASGISend, BaseMiddleware


class TimingMiddleware(BaseMiddleware):
    """
    Request timing middleware.

    Adds an X-Process-Time header to all responses indicating how long
    the request took to process in milliseconds.

    Usage:
        from django_api_kit.middleware import TimingMiddleware

        app = TimingMiddleware(app)
        # or with custom header name
        app = TimingMiddleware(app, header_name="X-Response-Time")
    """

    def __init__(
        self,
        app: ASGIApp,
        header_name: str = "X-Process-Time",
        include_unit: bool = True,
    ):
        """
        Initialize timing middleware.

        Args:
            app: The next ASGI application to call
            header_name: Name of the timing header
            include_unit: Whether to include "ms" unit in header value
        """
        super().__init__(app)
        self.header_name = header_name.lower().encode()
        self.include_unit = include_unit

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: ASGIReceive,
        send: ASGISend,
    ) -> None:
        """Process request and add timing header."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        start_time = time.perf_counter()

        async def send_with_timing(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                # Calculate processing time
                process_time = (time.perf_counter() - start_time) * 1000

                if self.include_unit:
                    time_str = f"{process_time:.2f}ms"
                else:
                    time_str = f"{process_time:.2f}"

                headers = list(message.get("headers", []))
                headers.append((self.header_name, time_str.encode()))
                message = {**message, "headers": headers}

            await send(message)

        await self.app(scope, receive, send_with_timing)
