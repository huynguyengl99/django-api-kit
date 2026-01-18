"""
django_api_kit Request wrapper.

Provides a DRF-like request interface built on Django's ASGIRequest.
"""

import io
from typing import Any

from django.core.handlers.asgi import ASGIRequest as DjangoASGIRequest
from django.http import QueryDict

import msgspec


class RequestContext:
    """
    Context object for storing resolved objects and params.

    This is a simple namespace where resolvers store loaded domain objects
    and the framework stores parsed path/query params.

    Example:
        request.ctx.path = ArticlePath(article_id=123)
        request.ctx.query = ArticleQuery(limit=10)
        request.ctx.article = await Article.objects.aget(pk=123)
        request.ctx.workspace_member = member
    """

    pass


class Request(DjangoASGIRequest):
    """
    django_api_kit Request class, extending Django's ASGIRequest.

    Provides DRF-like features:
    - request.data: Parsed request body (JSON via msgspec)
    - request.query_params: Query string parameters
    - request.user: Authenticated user
    - request.auth: Authentication info
    - request.path_params: URL path parameters from router

    This is similar to how DRF's Request wraps Django's HttpRequest.
    """

    def __init__(self, scope: dict[str, Any], body: bytes = b""):
        # Create a file-like object for the body
        body_file = io.BytesIO(body)

        # Initialize Django's ASGIRequest
        super().__init__(scope, body_file)

        # Store raw body for data parsing
        self._raw_body = body
        self._parsed_data: dict[str, Any] | None = None
        self._path_params: dict[str, str] = scope.get("path_params", {})

        # Auth attributes (set by authentication classes)
        self._auth: Any = scope.get("auth")

        # Context for storing resolved objects and params
        self.ctx = RequestContext()

    @property
    def path_params(self) -> dict[str, str]:
        """URL path parameters (from router)."""
        return self._path_params

    @path_params.setter
    def path_params(self, value: dict[str, str]) -> None:
        """Set URL path parameters."""
        self._path_params = value

    @property
    def query_params(self) -> QueryDict:
        """
        Query string parameters.

        Alias for Django's self.GET for DRF compatibility.
        """
        return self.GET

    def query_param(self, name: str, default: str | None = None) -> str | None:
        """
        Get a single query parameter by name.

        Args:
            name: Parameter name
            default: Default value if not found

        Returns:
            The parameter value or default
        """
        return self.query_params.get(name, default)

    @property
    def data(self) -> dict[str, Any]:
        """
        Parsed request body.

        Uses msgspec for JSON parsing (much faster than json module).
        Falls back to POST data for form submissions.
        """
        if self._parsed_data is None:
            content_type = self.content_type.lower() if self.content_type else ""

            if "application/json" in content_type:
                if self._raw_body:
                    try:
                        self._parsed_data = msgspec.json.decode(self._raw_body)
                    except (msgspec.DecodeError, UnicodeDecodeError):
                        self._parsed_data = {}
                else:
                    self._parsed_data = {}
            elif "application/x-www-form-urlencoded" in content_type:
                self._parsed_data = dict(self.POST)
            elif "multipart/form-data" in content_type:
                self._parsed_data = dict(self.POST)
            # Try JSON parsing as default
            elif self._raw_body:
                try:
                    self._parsed_data = msgspec.json.decode(self._raw_body)
                except (msgspec.DecodeError, UnicodeDecodeError):
                    self._parsed_data = {}
            else:
                self._parsed_data = {}

        return self._parsed_data

    @property
    def auth(self) -> Any:
        """Authentication info (set by authentication classes)."""
        return self._auth

    @auth.setter
    def auth(self, value: Any) -> None:
        """Set authentication info."""
        self._auth = value

    @property
    def client_host(self) -> str | None:
        """Client host address."""
        client = self.scope.get("client")
        return client[0] if client else None

    @property
    def client_port(self) -> int | None:
        """Client port."""
        client = self.scope.get("client")
        return client[1] if client else None

    def __repr__(self) -> str:
        return f"<Request {self.method} {self.path}>"


def create_request(scope: dict[str, Any], body: bytes) -> Request:
    """
    Factory function to create a Request from ASGI scope and body.

    This handles any necessary setup for the request object.
    """
    request = Request(scope, body)
    return request
