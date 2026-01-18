"""
django_api_kit Application.

Main entry point for creating async API applications.
"""

from collections.abc import Callable, Coroutine, Sequence
from typing import Any

from django.conf import settings

from .responses import encode_json
from .router import Route, Router, RouterApplication
from .views.viewset import ViewSet

# Type alias for ASGI application
ASGIApp = Callable[
    [dict[str, Any], Callable[[], Coroutine[Any, Any, dict[str, Any]]], Callable[[dict[str, Any]], Coroutine[Any, Any, None]]],
    Coroutine[Any, Any, None],
]


class DjangoAPI:
    """
    Main async API application.

    This is the central registry for your API, similar to FastAPI() or NinjaAPI().

    Usage:
        from django_api_kit import DjangoAPI

        api = DjangoAPI(
            title="My API",
            version="1.0.0",
            docs_url="/docs",
        )

        @api.get("/health")
        async def health_check(request):
            return {"status": "ok"}

        @api.viewset("/articles")
        class ArticleViewSet(ModelViewSet):
            queryset = Article.objects.all()
            output = ArticleOut
    """

    def __init__(
        self,
        title: str = "Django API Kit",
        version: str = "1.0.0",
        description: str = "",
        docs_url: str | None = "/docs",
        openapi_url: str | None = "/openapi.json",
        prefix: str = "",
    ):
        self.title = title
        self.version = version
        self.description = description
        self.docs_url = docs_url
        self.openapi_url = openapi_url
        self.prefix = prefix

        # Create the main router
        self.router = Router(prefix=prefix)

        # Store registered viewsets for OpenAPI generation
        self._viewsets: list[tuple[str, type[ViewSet]]] = []

        # Track if OpenAPI routes have been set up
        self._openapi_setup = False

    # Delegate route registration to router

    def get(
        self, path: str, name: str | None = None
    ) -> Callable[[Any], Any]:
        """Register a GET endpoint."""
        return self.router.get(path, name=name)

    def post(
        self, path: str, name: str | None = None
    ) -> Callable[[Any], Any]:
        """Register a POST endpoint."""
        return self.router.post(path, name=name)

    def put(
        self, path: str, name: str | None = None
    ) -> Callable[[Any], Any]:
        """Register a PUT endpoint."""
        return self.router.put(path, name=name)

    def patch(
        self, path: str, name: str | None = None
    ) -> Callable[[Any], Any]:
        """Register a PATCH endpoint."""
        return self.router.patch(path, name=name)

    def delete(
        self, path: str, name: str | None = None
    ) -> Callable[[Any], Any]:
        """Register a DELETE endpoint."""
        return self.router.delete(path, name=name)

    def route(
        self,
        path: str,
        methods: Sequence[str] | None = None,
        name: str | None = None,
    ) -> Callable[[Any], Any]:
        """Register a route with custom methods."""
        return self.router.route(path, methods=methods, name=name)

    def viewset(
        self, path: str, basename: str | None = None
    ) -> Callable[[type[ViewSet]], type[ViewSet]]:
        """
        Register a ViewSet.

        Creates standard REST routes for the ViewSet.
        """
        def decorator(viewset_class: type[ViewSet]) -> type[ViewSet]:
            self.router.register_viewset(path, viewset_class, basename)
            self._viewsets.append((path, viewset_class))
            return viewset_class

        return decorator

    def register(
        self, path: str, basename: str | None = None
    ) -> Callable[[type[ViewSet]], type[ViewSet]]:
        """Alias for viewset() decorator."""
        return self.viewset(path, basename)

    def include_router(self, router: Router, prefix: str = "") -> None:
        """Include routes from another router."""
        self.router.include(router, prefix=prefix)

    @property
    def routes(self) -> list[Route]:
        """Get all registered routes."""
        return self.router.routes

    def as_asgi(self) -> RouterApplication:
        """Return an ASGI application."""
        # Auto-setup OpenAPI routes if configured
        if self.docs_url or self.openapi_url:
            self.setup_openapi()
        return RouterApplication(self.router)

    def get_openapi_schema(self) -> dict[str, Any]:
        """
        Generate OpenAPI schema for this API.

        Uses the OpenAPIGenerator to create a full schema from msgspec structs.
        """
        from .openapi import OpenAPIGenerator

        generator = OpenAPIGenerator(self)
        return generator.generate()

    def setup_openapi(self) -> None:
        """
        Register OpenAPI documentation routes.

        Call this after all routes are registered, or it will be called
        automatically when as_asgi() is invoked.
        """
        if not self._openapi_setup:
            from .openapi.views import register_openapi_routes

            register_openapi_routes(self)
            self._openapi_setup = True


class DjangoAPIApplication:
    """
    ASGI application that combines DjangoAPI with Django fallback.

    Supports two routing modes:

    1. Priority-based routing (api_prefix=""):
       - New router tries to handle ALL paths first
       - If no route matches, falls back to Django
       - Both can handle same paths (e.g., /api/*), new router takes priority

    2. Prefix-based routing (api_prefix="/api"):
       - Paths starting with prefix → new router (prefix stripped)
       - All other paths → Django fallback
       - Legacy behavior for backward compatibility

    Usage:
        from django_api_kit import DjangoAPI, DjangoAPIApplication
        from django.core.asgi import get_asgi_application

        api = DjangoAPI()
        django_app = get_asgi_application()

        # Priority-based (new router first, no prefix needed)
        application = DjangoAPIApplication(api, fallback=django_app, api_prefix="")

        # Prefix-based (traditional)
        application = DjangoAPIApplication(api, fallback=django_app, api_prefix="/api")
    """

    def __init__(
        self,
        api: DjangoAPI,
        fallback: ASGIApp | None = None,
        api_prefix: str = "/api",
    ):
        self.api = api
        self.fallback = fallback
        self.api_prefix = api_prefix.rstrip("/")

        # Create the router app
        router_app = api.as_asgi()

        # Wrap with debug middleware in DEBUG mode
        if settings.DEBUG:
            from .debug import DebugMiddleware

            router_app = DebugMiddleware(router_app)

        self._router_app = router_app

    async def __call__(
        self,
        scope: dict[str, Any],
        receive: Callable[[], Coroutine[Any, Any, dict[str, Any]]],
        send: Callable[[dict[str, Any]], Coroutine[Any, Any, None]],
    ) -> None:
        """ASGI entry point."""
        if scope["type"] != "http":
            if self.fallback:
                await self.fallback(scope, receive, send)
            return

        path = scope.get("path", "/")
        method = scope.get("method", "GET")

        # If api_prefix is empty, try router first with full path (new behavior)
        # This allows both Django and new router to handle the same paths,
        # with new router taking priority
        if not self.api_prefix:
            # Check if router can handle this path
            if self._router_app.can_handle(path, method):
                # Router handles it - pass through without modification
                await self._router_app(scope, receive, send)
            elif self.fallback:
                # Router can't handle it - try Django fallback
                await self.fallback(scope, receive, send)
            else:
                # No fallback and router can't handle - 404
                await self._send_404(send)
        else:
            # Legacy behavior: use api_prefix to determine routing
            # Check if path matches API prefix
            if path.startswith(self.api_prefix):
                # Strip the api_prefix from path for routing
                stripped_path = path[len(self.api_prefix):] or "/"
                # Store api_prefix in scope for OpenAPI generation
                modified_scope = {**scope, "path": stripped_path, "api_prefix": self.api_prefix}
                await self._router_app(modified_scope, receive, send)
            elif self.fallback:
                await self.fallback(scope, receive, send)
            else:
                # No fallback and not an API route - 404
                await self._send_404(send)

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
