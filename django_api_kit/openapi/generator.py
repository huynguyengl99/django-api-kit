"""
OpenAPI schema generator for django_api_kit framework.
"""

import re
from typing import Any

import msgspec

from ..app import DjangoAPI
from ..router import Route
from .schema import collect_struct_schemas


class OpenAPIGenerator:
    """
    Generate OpenAPI 3.1 schema from a DjangoAPI instance.

    Usage:
        from django_api_kit import DjangoAPI
        from django_api_kit.openapi import OpenAPIGenerator

        api = DjangoAPI(title="My API", version="1.0.0")
        generator = OpenAPIGenerator(api)
        schema = generator.generate()
    """

    def __init__(self, api: DjangoAPI, server_url: str = ""):
        self.api = api
        self.server_url = server_url
        self._schemas: dict[str, dict[str, Any]] = {}

    # Paths to exclude from OpenAPI schema (documentation and debug routes)
    EXCLUDED_PATHS = {"/openapi.json", "/docs", "/docs/swagger", "/docs/redoc", "/docs/scalar", "/_debug/data", "/_debug/history"}

    def generate(self) -> dict[str, Any]:
        """Generate the complete OpenAPI schema."""
        schema: dict[str, Any] = {
            "openapi": "3.1.0",
            "info": {
                "title": self.api.title,
                "version": self.api.version,
                "description": self.api.description,
            },
            "paths": {},
            "components": {
                "schemas": {},
            },
        }

        # Add server URL if provided
        if self.server_url:
            schema["servers"] = [{"url": self.server_url}]

        # Generate paths from routes (excluding documentation routes)
        for route in self.api.routes:
            if route.path not in self.EXCLUDED_PATHS:
                self._add_route_to_schema(schema, route)

        # Add collected schemas
        schema["components"]["schemas"] = self._schemas

        return schema

    def _add_route_to_schema(
        self, schema: dict[str, Any], route: Route
    ) -> None:
        """Add a route to the OpenAPI schema."""
        # Convert path parameters from {param:type} to {param}
        openapi_path = re.sub(r"\{(\w+):\w+\}", r"{\1}", route.path)

        if openapi_path not in schema["paths"]:
            schema["paths"][openapi_path] = {}

        # Extract path parameters
        path_params = re.findall(r"\{(\w+)(?::\w+)?\}", route.path)

        for method in route.methods:
            method_lower = method.lower()
            operation = self._create_operation(route, method, path_params)
            schema["paths"][openapi_path][method_lower] = operation

    def _create_operation(
        self,
        route: Route,
        method: str,
        path_params: list[str],
    ) -> dict[str, Any]:
        """Create an OpenAPI operation for a route."""
        operation: dict[str, Any] = {
            "operationId": route.name or f"{method.lower()}_{route.path.replace('/', '_')}",
            "responses": {
                "200": {
                    "description": "Successful response",
                    "content": {
                        "application/json": {
                            "schema": {"type": "object"},
                        },
                    },
                },
            },
        }

        # Add summary from action name
        if route.action:
            operation["summary"] = route.action.replace("_", " ").title()
        else:
            operation["summary"] = route.name or f"{method} {route.path}"

        # Add tags from basename
        if route.name:
            # Extract resource name from route name (e.g., "article-list" -> "article")
            parts = route.name.split("-")
            if len(parts) >= 2:
                operation["tags"] = [parts[0].title()]

        # Add path parameters
        if path_params:
            operation["parameters"] = []
            for param in path_params:
                operation["parameters"].append({
                    "name": param,
                    "in": "path",
                    "required": True,
                    "schema": {"type": "string"},
                })

        # Try to get schema from ViewSet
        handler = route.handler
        if isinstance(handler, type):
            self._add_viewset_schemas(operation, handler, method, route.action)

        return operation

    def _add_viewset_schemas(
        self,
        operation: dict[str, Any],
        viewset_class: type,
        method: str,
        action: str | None,
    ) -> None:
        """Add request/response schemas from ViewSet."""
        # Check for output schema
        output_schema = getattr(viewset_class, "output", None)
        if output_schema and isinstance(output_schema, type) and issubclass(
            output_schema, msgspec.Struct
        ):
            self._register_schema(output_schema)

            # Determine if list or single response
            if action == "list":
                response_schema = {
                    "type": "array",
                    "items": {"$ref": f"#/components/schemas/{output_schema.__name__}"},
                }
            else:
                response_schema = {
                    "$ref": f"#/components/schemas/{output_schema.__name__}"
                }

            operation["responses"]["200"]["content"]["application/json"]["schema"] = (
                response_schema
            )

        # Check for input schema (for POST/PUT/PATCH)
        input_schema = getattr(viewset_class, "input", None)
        if input_schema and method.upper() in ("POST", "PUT", "PATCH"):
            if isinstance(input_schema, type) and issubclass(
                input_schema, msgspec.Struct
            ):
                self._register_schema(input_schema)
                operation["requestBody"] = {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "$ref": f"#/components/schemas/{input_schema.__name__}"
                            },
                        },
                    },
                }

    def _register_schema(self, struct_type: type[msgspec.Struct]) -> None:
        """Register a msgspec Struct schema."""
        if struct_type.__name__ not in self._schemas:
            schemas = collect_struct_schemas(struct_type)
            self._schemas.update(schemas)
