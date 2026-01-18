"""
Search filter for django_api_kit.
"""

from functools import reduce
from operator import or_
from typing import Any

from django.db.models import Q, QuerySet

from ..request import Request
from ..views.base import View
from .base import BaseFilterBackend


class SearchFilter(BaseFilterBackend):
    """
    Filter that searches across specified fields.

    DRF-compatible search filter. Supports searching across multiple fields
    with various lookup types.

    Usage:
        class ArticleViewSet(ModelViewSet):
            queryset = Article.objects.all()
            filter_backends = [SearchFilter]
            search_fields = ['title', 'content', 'author__name']

    Query parameter:
        ?search=term

    Search field prefixes:
        '^' - starts with (istartswith)
        '=' - exact match (iexact)
        '@' - full-text search (search) - PostgreSQL only
        '$' - regex (iregex)
        None - contains (icontains) - default
    """

    search_param = "search"
    search_title = "Search"
    search_description = "Search term"

    def filter_queryset(
        self,
        request: Request,
        queryset: QuerySet[Any],
        view: View,
    ) -> QuerySet[Any]:
        """Apply search filter to queryset."""
        search_fields = getattr(view, "search_fields", None)
        search_term = request.query_params.get(self.search_param, "")

        if not search_fields or not search_term:
            return queryset

        search_term = search_term.strip()
        if not search_term:
            return queryset

        # Build Q objects for each search field
        orm_lookups = [
            self._construct_search(field, search_term)
            for field in search_fields
        ]

        # Combine with OR
        if orm_lookups:
            queryset = queryset.filter(reduce(or_, orm_lookups))

        return queryset

    def _construct_search(self, field: str, search_term: str) -> Q:
        """Construct a Q object for a single field search."""
        lookup_type = "icontains"

        if field.startswith("^"):
            field = field[1:]
            lookup_type = "istartswith"
        elif field.startswith("="):
            field = field[1:]
            lookup_type = "iexact"
        elif field.startswith("@"):
            field = field[1:]
            lookup_type = "search"
        elif field.startswith("$"):
            field = field[1:]
            lookup_type = "iregex"

        lookup = f"{field}__{lookup_type}"
        return Q(**{lookup: search_term})

    def get_schema_operation_parameters(
        self, view: View
    ) -> list[dict[str, Any]]:
        """Return OpenAPI parameter for search."""
        return [
            {
                "name": self.search_param,
                "in": "query",
                "required": False,
                "description": self.search_description,
                "schema": {"type": "string"},
            }
        ]
