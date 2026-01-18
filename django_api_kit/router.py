"""
django_api_kit Router - URL routing for async API views.

Pure ASGI routing without Django URLs dependency.
"""

import re
from collections.abc import Callable, Coroutine, Sequence
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from .request import Request
from .responses import Response, encode_json

if TYPE_CHECKING:
    from .views import View, ViewSet


# Type alias for handler functions
HandlerFunc = Callable[[Request], Coroutine[Any, Any, Response]]


@dataclass
class Route:
    """
    A single route definition.
    """

    path: str
    handler: type["View"] | HandlerFunc
    methods: list[str] = field(default_factory=lambda: ["GET"])
    name: str | None = None
    action: str | None = None  # For ViewSet actions

    # Compiled regex for path matching
    _pattern: re.Pattern[str] | None = None
    _param_names: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Compile the path pattern."""
        self._compile_pattern()

    def _compile_pattern(self) -> None:
        """Compile path to regex pattern."""
        # Convert path params like {id} or {id:int} to regex groups
        pattern = self.path

        # Find all parameters
        param_pattern = re.compile(r"\{(\w+)(?::(\w+))?\}")
        self._param_names = []

        def replace_param(match: re.Match[str]) -> str:
            name = match.group(1)
            type_hint = match.group(2)
            self._param_names.append(name)

            # Type-based regex
            if type_hint == "int":
                return rf"(?P<{name}>\d+)"
            elif type_hint == "str":
                return rf"(?P<{name}>[^/]+)"
            elif type_hint == "path":
                return rf"(?P<{name}>.+)"
            else:
                return rf"(?P<{name}>[^/]+)"

        pattern = param_pattern.sub(replace_param, pattern)

        # Ensure pattern matches full path
        if not pattern.endswith("$"):
            pattern = pattern + "$"
        if not pattern.startswith("^"):
            pattern = "^" + pattern

        self._pattern = re.compile(pattern)

    def match(self, path: str) -> dict[str, str] | None:
        """
        Check if the path matches this route.

        Returns path parameters if matched, None otherwise.
        """
        if self._pattern is None:
            return None

        match = self._pattern.match(path)
        if match:
            return match.groupdict()
        return None


class Router:
    """
    URL router for async API views.

    Usage:
        router = Router()

        @router.get("/items")
        async def list_items(request: Request) -> Response:
            return Response(data=[...])

        @router.post("/items")
        async def create_item(request: Request) -> Response:
            return Response(data={...}, status=201)

        @router.viewset("/articles")
        class ArticleViewSet(ModelViewSet):
            queryset = Article.objects.all()
    """

    def __init__(self, prefix: str = ""):
        self.prefix = prefix.rstrip("/")
        self.routes: list[Route] = []

    def add_route(
        self,
        path: str,
        handler: type["View"] | HandlerFunc,
        methods: Sequence[str] | None = None,
        name: str | None = None,
        action: str | None = None,
    ) -> Route:
        """Add a route to the router."""
        full_path = self.prefix + path
        route = Route(
            path=full_path,
            handler=handler,
            methods=list(methods) if methods else ["GET"],
            name=name,
            action=action,
        )
        self.routes.append(route)
        return route

    def route(
        self,
        path: str,
        methods: Sequence[str] | None = None,
        name: str | None = None,
    ) -> Callable[[Any], Any]:
        """Decorator to register a route with custom methods."""

        def decorator(handler: Any) -> Any:
            self.add_route(path, handler, methods=methods, name=name)
            return handler

        return decorator

    def get(self, path: str, name: str | None = None) -> Callable[[Any], Any]:
        """Register a GET route."""
        return self.route(path, methods=["GET"], name=name)

    def post(self, path: str, name: str | None = None) -> Callable[[Any], Any]:
        """Register a POST route."""
        return self.route(path, methods=["POST"], name=name)

    def put(self, path: str, name: str | None = None) -> Callable[[Any], Any]:
        """Register a PUT route."""
        return self.route(path, methods=["PUT"], name=name)

    def patch(self, path: str, name: str | None = None) -> Callable[[Any], Any]:
        """Register a PATCH route."""
        return self.route(path, methods=["PATCH"], name=name)

    def delete(self, path: str, name: str | None = None) -> Callable[[Any], Any]:
        """Register a DELETE route."""
        return self.route(path, methods=["DELETE"], name=name)

    def register_viewset(
        self,
        path: str,
        viewset_class: type["ViewSet"],
        basename: str | None = None,
    ) -> None:
        """
        Register a ViewSet with standard REST routes.

        Creates routes for:
        - GET /path/ -> list
        - POST /path/ -> create
        - GET /path/{pk}/ -> retrieve
        - PUT /path/{pk}/ -> update
        - PATCH /path/{pk}/ -> partial_update
        - DELETE /path/{pk}/ -> destroy
        """
        if basename is None:
            # Generate basename from path
            basename = path.strip("/").replace("/", "-") or "root"

        # Normalize path
        path = path.rstrip("/")
        if not path.startswith("/"):
            path = "/" + path

        # Store basename on the viewset
        viewset_class.basename = basename

        # List/Create routes
        self.add_route(
            path + "/",
            viewset_class,
            methods=["GET"],
            name=f"{basename}-list",
            action="list",
        )
        self.add_route(
            path + "/",
            viewset_class,
            methods=["POST"],
            name=f"{basename}-create",
            action="create",
        )

        # Detail routes
        detail_path = path + "/{pk:int}/"
        self.add_route(
            detail_path,
            viewset_class,
            methods=["GET"],
            name=f"{basename}-detail",
            action="retrieve",
        )
        self.add_route(
            detail_path,
            viewset_class,
            methods=["PUT"],
            name=f"{basename}-update",
            action="update",
        )
        self.add_route(
            detail_path,
            viewset_class,
            methods=["PATCH"],
            name=f"{basename}-partial-update",
            action="partial_update",
        )
        self.add_route(
            detail_path,
            viewset_class,
            methods=["DELETE"],
            name=f"{basename}-destroy",
            action="destroy",
        )

    def viewset(
        self, path: str, basename: str | None = None
    ) -> Callable[[type["ViewSet"]], type["ViewSet"]]:
        """Decorator to register a ViewSet."""

        def decorator(viewset_class: type["ViewSet"]) -> type["ViewSet"]:
            self.register_viewset(path, viewset_class, basename)
            return viewset_class

        return decorator

    def include(self, router: "Router", prefix: str = "") -> None:
        """Include routes from another router."""
        for route in router.routes:
            new_path = prefix + route.path
            self.routes.append(
                Route(
                    path=new_path,
                    handler=route.handler,
                    methods=route.methods,
                    name=route.name,
                    action=route.action,
                )
            )


class RouterApplication:
    """
    ASGI application that routes requests to handlers.

    This is the main ASGI entry point for the router.
    """

    def __init__(self, router: Router):
        self.router = router

    def can_handle(self, path: str, method: str = "GET") -> bool:
        """
        Check if this router can handle the given path and method.

        Returns True if a matching route exists, False otherwise.
        """
        for route in self.router.routes:
            path_params = route.match(path)
            if path_params is not None and method in route.methods:
                return True
        return False

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Coroutine[Any, Any, dict[str, Any]]],
        send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        """ASGI entry point."""
        if scope["type"] != "http":
            return

        path = scope.get("path", "/")
        method = scope.get("method", "GET")

        # Find matching route
        for route in self.router.routes:
            path_params = route.match(path)
            if path_params is not None and method in route.methods:
                await self._handle_route(
                    route, path_params, scope, receive, send
                )
                return

        # No route found
        await self._send_404(send)

    async def _handle_route(
        self,
        route: Route,
        path_params: dict[str, str],
        scope: dict[str, Any],
        receive: Callable[[], Coroutine[Any, Any, dict[str, Any]]],
        send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        """Handle a matched route."""
        # Read the request body
        body_parts: list[bytes] = []
        while True:
            message = await receive()
            body_parts.append(message.get("body", b""))
            if not message.get("more_body", False):
                break
        body = b"".join(body_parts)

        # Add path params to scope
        scope["path_params"] = path_params

        handler = route.handler

        # Check if handler is a class (View/ViewSet) or function
        if isinstance(handler, type):
            # View or ViewSet class
            view = handler()
            view.scope = scope
            view._send = send

            # For ViewSets, set the action
            if route.action:
                view.action = route.action

            await view.handle(body)
        else:
            # Function-based handler
            request = Request(scope, body)
            request.path_params = path_params
            response = await handler(request)

            # Send response
            await self._send_response(send, response)

    async def _send_response(
        self,
        send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
        response: Response,
    ) -> None:
        """Send an HTTP response."""
        body = response.body
        await send({
            "type": "http.response.start",
            "status": response.status_code,
            "headers": response.headers,
        })
        await send({
            "type": "http.response.body",
            "body": body,
        })

    async def _send_404(
        self,
        send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        """Send a 404 Not Found response."""
        body = encode_json({"detail": "Not found.", "code": "not_found"})
        await send({
            "type": "http.response.start",
            "status": 404,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
            ],
        })
        await send({
            "type": "http.response.body",
            "body": body,
        })
