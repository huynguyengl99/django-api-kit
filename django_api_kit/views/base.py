"""
django_api_kit base View class.

Provides the foundation for all async API views.
Pure ASGI implementation - no Django Channels dependency.
"""

import traceback
from collections.abc import Callable, Coroutine, Sequence
from typing import TYPE_CHECKING, Any

from ..exceptions import APIException, MethodNotAllowed, PermissionDenied
from ..permissions import AllowAny, BasePermission
from ..request import Request
from ..responses import Response, StreamingResponse, encode_json
from ..status import HTTP_500_INTERNAL_SERVER_ERROR

if TYPE_CHECKING:
    # Type alias for ASGI send callable
    ASGISend = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


class View:
    """
    Base class for async API views.

    Pure ASGI implementation without Django Channels dependency.

    Subclass and implement HTTP method handlers:
        async def get(self, request: Request) -> Response
        async def post(self, request: Request) -> Response
        async def put(self, request: Request) -> Response
        async def patch(self, request: Request) -> Response
        async def delete(self, request: Request) -> Response

    Class attributes:
        permission_classes: List of permission classes to check
        content_type: Default response content type
    """

    permission_classes: Sequence[type[BasePermission]] = [AllowAny]
    content_type: str = "application/json"

    # HTTP methods that this view can handle
    http_method_names = ["get", "post", "put", "patch", "delete", "head", "options"]

    def __init__(self) -> None:
        self.scope: dict[str, Any] = {}
        self._send: ASGISend | None = None

    async def handle(self, body: bytes) -> None:
        """
        Main entry point - dispatches to appropriate HTTP method handler.
        """
        if self._send is None:
            raise RuntimeError("View._send not set. View must be called via router.")

        # Create request object
        request = Request(self.scope, body)

        try:
            # Check permissions
            await self.check_permissions(request)

            # Dispatch to method handler
            response = await self.dispatch(request)

            # Send response
            await self.send_api_response(response)

        except APIException as exc:
            await self.send_error_response(exc)
        except Exception:
            await self.handle_exception()

    async def dispatch(self, request: Request) -> Response | Any:
        """
        Dispatch request to the appropriate handler method.
        """
        method = request.method.lower()

        if method == "head":
            method = "get"

        if method not in self.http_method_names:
            raise MethodNotAllowed(request.method)

        handler = getattr(self, method, None)
        if handler is None:
            raise MethodNotAllowed(request.method)

        return await handler(request)

    async def check_permissions(self, request: Request) -> None:
        """
        Check if the request has permission to proceed.

        Raises PermissionDenied if any permission check fails.
        """
        for permission_class in self.permission_classes:
            permission = permission_class()
            if not await permission.has_permission(request, self):
                raise PermissionDenied()

    async def check_object_permissions(self, request: Request, obj: Any) -> None:
        """
        Check if the request has permission for a specific object.

        Raises PermissionDenied if any permission check fails.
        """
        for permission_class in self.permission_classes:
            permission = permission_class()
            if not await permission.has_object_permission(request, self, obj):
                raise PermissionDenied()

    async def send_api_response(self, response: Response | Any) -> None:
        """
        Send an API response.

        Handles both Response objects and raw data.
        """
        if isinstance(response, StreamingResponse):
            await self._send_streaming_response(response)
        elif isinstance(response, Response):
            await self._send_http_response(
                response.status_code,
                response.body,
                response.headers,
            )
        else:
            # Raw data - wrap in Response
            wrapped = Response(data=response)
            await self._send_http_response(
                wrapped.status_code,
                wrapped.body,
                wrapped.headers,
            )

    async def _send_http_response(
        self,
        status: int,
        body: bytes,
        headers: list[tuple[bytes, bytes]] | None = None,
    ) -> None:
        """Send an HTTP response using ASGI protocol."""
        if self._send is None:
            raise RuntimeError("View._send not set")

        if headers is None:
            headers = []

        # Ensure content-length is set
        has_content_length = any(h[0].lower() == b"content-length" for h in headers)
        if not has_content_length:
            headers = list(headers) + [(b"content-length", str(len(body)).encode())]

        await self._send({
            "type": "http.response.start",
            "status": status,
            "headers": headers,
        })
        await self._send({
            "type": "http.response.body",
            "body": body,
        })

    async def _send_streaming_response(self, response: StreamingResponse) -> None:
        """Send a streaming response."""
        if self._send is None:
            raise RuntimeError("View._send not set")

        await self._send({
            "type": "http.response.start",
            "status": response.status_code,
            "headers": response.headers,
        })

        async for chunk in response.content:
            if isinstance(chunk, str):
                chunk = chunk.encode("utf-8")
            await self._send({
                "type": "http.response.body",
                "body": chunk,
                "more_body": True,
            })

        await self._send({
            "type": "http.response.body",
            "body": b"",
            "more_body": False,
        })

    async def send_error_response(self, exc: APIException) -> None:
        """Send an error response."""
        error_body = encode_json({"detail": exc.detail, "code": exc.code})
        headers: list[tuple[bytes, bytes]] = [
            (b"content-type", b"application/json"),
        ]
        await self._send_http_response(exc.status_code, error_body, headers)

    async def handle_exception(self) -> None:
        """Handle unexpected exceptions."""
        traceback.print_exc()

        error_body = encode_json({"detail": "Internal server error.", "code": "error"})
        headers: list[tuple[bytes, bytes]] = [
            (b"content-type", b"application/json"),
        ]
        await self._send_http_response(
            HTTP_500_INTERNAL_SERVER_ERROR, error_body, headers
        )

    async def options(self, request: Request) -> Response:  # noqa: ARG002
        """Handle OPTIONS requests."""
        allowed_methods = [
            method.upper()
            for method in self.http_method_names
            if hasattr(self, method)
        ]
        return Response(
            data=None,
            status=200,
            headers={"Allow": ", ".join(allowed_methods)},
        )

    @classmethod
    def as_asgi(cls) -> Callable[
        [dict[str, Any], Callable[[], Coroutine[Any, Any, dict[str, Any]]], Callable[[dict[str, Any]], Coroutine[Any, Any, None]]],
        Coroutine[Any, Any, None],
    ]:
        """
        Return an ASGI application for this view.

        This allows using the view directly as an ASGI app:
            app = MyView.as_asgi()

        Useful for testing and direct ASGI integration.
        """
        async def app(
            scope: dict[str, Any],
            receive: Callable[[], Coroutine[Any, Any, dict[str, Any]]],
            send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
        ) -> None:
            if scope["type"] != "http":
                return

            # Read the request body
            body_parts: list[bytes] = []
            while True:
                message = await receive()
                body_parts.append(message.get("body", b""))
                if not message.get("more_body", False):
                    break
            body = b"".join(body_parts)

            # Create and run the view
            view = cls()
            view.scope = scope
            view._send = send
            await view.handle(body)

        return app
