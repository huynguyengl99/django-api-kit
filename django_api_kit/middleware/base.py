"""
Base middleware class for django_api_kit.
"""

from collections.abc import Callable, Coroutine
from typing import Any

# Type aliases for ASGI
ASGIReceive = Callable[[], Coroutine[Any, Any, dict[str, Any]]]
ASGISend = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]
ASGIApp = Callable[
    [dict[str, Any], ASGIReceive, ASGISend],
    Coroutine[Any, Any, None],
]


class BaseMiddleware:
    """
    Base class for ASGI middleware.

    Subclass this and override the __call__ method to create custom middleware.

    Usage:
        class MyMiddleware(BaseMiddleware):
            async def __call__(self, scope, receive, send):
                # Pre-processing
                print("Before request")

                # Call next middleware/app
                await self.app(scope, receive, send)

                # Post-processing
                print("After request")
    """

    def __init__(self, app: ASGIApp, **options: Any):
        """
        Initialize middleware.

        Args:
            app: The next ASGI application to call
            **options: Middleware-specific options
        """
        self.app = app
        self.options = options

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: ASGIReceive,
        send: ASGISend,
    ) -> None:
        """
        Process the request.

        Override this method in subclasses.
        """
        await self.app(scope, receive, send)
