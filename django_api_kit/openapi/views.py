"""
OpenAPI documentation views.

Provides endpoints for:
- /openapi.json - OpenAPI schema
- /docs - Swagger UI
- /redoc - ReDoc
- /docs/scalar - Scalar
"""

from functools import lru_cache
from pathlib import Path

from django.conf import settings

from ..app import DjangoAPI
from ..request import Request
from ..responses import Response
from ..views import View

# Templates directory
TEMPLATES_DIR = Path(__file__).parent / "templates"


@lru_cache(maxsize=8)
def _load_template(name: str) -> str:
    """Load a template file and cache it."""
    return (TEMPLATES_DIR / name).read_text()


def create_openapi_views(api: DjangoAPI) -> dict[str, type[View]]:
    """
    Create OpenAPI documentation views for an API.

    Returns a dict of path -> View class mappings.
    """
    from ..debug.panel import DebugPanel
    from .generator import OpenAPIGenerator

    class OpenAPISchemaView(View):
        """Serves the OpenAPI JSON schema."""

        async def get(self, request: Request) -> Response:
            # Get the API prefix from scope (set by DjangoAPIApplication)
            server_url = request.scope.get("api_prefix", "/")

            generator = OpenAPIGenerator(api, server_url=server_url)
            schema = generator.generate()
            return Response(data=schema, status=200)

    def make_doc_view(
        template_name: str, relative_openapi_url: str, debug_endpoint: str
    ) -> type[View]:
        """Factory to create documentation views with correct OpenAPI URL."""

        class DocView(View):
            async def get(self, request: Request) -> Response:
                template = _load_template(template_name)
                html = template.format(
                    title=api.title,
                    openapi_url=relative_openapi_url,
                )

                # Inject debug panel in development
                if settings.DEBUG:
                    debug_panel = DebugPanel(debug_endpoint=debug_endpoint)
                    html = debug_panel.inject_into_html(html)

                return Response(
                    data=html,
                    status=200,
                    content_type="text/html",
                )

        return DocView

    views: dict[str, type[View]] = {}

    openapi_path = api.openapi_url or "/openapi.json"

    if api.openapi_url:
        views[api.openapi_url] = OpenAPISchemaView

    # Register all three documentation UIs
    if api.docs_url:
        # For /docs (root level), use ./openapi.json and ./_debug/data
        views[api.docs_url] = make_doc_view("swagger.html", "." + openapi_path, "./_debug/data")

        # For /docs/xxx (nested), use ../openapi.json and ../_debug/data
        views["/docs/swagger"] = make_doc_view("swagger.html", ".." + openapi_path, "../_debug/data")
        views["/docs/redoc"] = make_doc_view("redoc.html", ".." + openapi_path, "../_debug/data")
        views["/docs/scalar"] = make_doc_view("scalar.html", ".." + openapi_path, "../_debug/data")

    return views


def register_openapi_routes(api: DjangoAPI) -> None:
    """
    Register OpenAPI documentation routes on an API.

    Call this after all routes are registered.
    """
    from ..debug.views import register_debug_routes

    views = create_openapi_views(api)

    for path, view_class in views.items():
        api.router.add_route(path, view_class, methods=["GET"])

    # Register debug routes in development
    if settings.DEBUG:
        register_debug_routes(api)
