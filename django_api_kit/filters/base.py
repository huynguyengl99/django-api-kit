"""
Base filter backend for django_api_kit.
"""
from typing import Any

from django.db.models import QuerySet

from ..request import Request
from ..views.base import View


class BaseFilterBackend:
    """
    Base class for filter backends.

    Filter backends are used to filter querysets based on request parameters.
    Subclass this and implement the filter_queryset method.

    Usage:
        class MyFilter(BaseFilterBackend):
            def filter_queryset(self, request, queryset, view):
                # Apply filtering logic
                return queryset.filter(...)
    """

    def filter_queryset(
        self,
        request: Request,
        queryset: QuerySet[Any],
        view: View,
    ) -> QuerySet[Any]:
        """
        Filter the queryset.

        Override this method to implement filtering logic.

        Args:
            request: The current request
            queryset: The queryset to filter
            view: The view that called this filter

        Returns:
            The filtered queryset
        """
        raise NotImplementedError

    def get_schema_fields(self, view: View) -> list[dict[str, Any]]:
        """
        Return OpenAPI schema fields for this filter.

        Override to add filter parameters to OpenAPI schema.
        """
        return []

    def get_schema_operation_parameters(
        self, view: View
    ) -> list[dict[str, Any]]:
        """
        Return OpenAPI operation parameters.

        Override to add query parameters to OpenAPI schema.
        """
        return []
