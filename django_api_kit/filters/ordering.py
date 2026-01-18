"""
Ordering filter for django_api_kit.
"""
from typing import Any

from django.db.models import QuerySet

from ..request import Request
from ..views.base import View
from .base import BaseFilterBackend


class OrderingFilter(BaseFilterBackend):
    """
    Filter that allows ordering by specified fields.

    DRF-compatible ordering filter. Supports ascending and descending order.

    Usage:
        class ArticleViewSet(ModelViewSet):
            queryset = Article.objects.all()
            filter_backends = [OrderingFilter]
            ordering_fields = ['created_at', 'title', 'author__name']
            ordering = ['-created_at']  # Default ordering

    Query parameters:
        ?ordering=title        # Ascending by title
        ?ordering=-title       # Descending by title
        ?ordering=title,-date  # Multiple fields
    """

    ordering_param = "ordering"
    ordering_title = "Ordering"
    ordering_description = "Which field to use when ordering the results."

    def filter_queryset(
        self,
        request: Request,
        queryset: QuerySet[Any],
        view: View,
    ) -> QuerySet[Any]:
        """Apply ordering to queryset."""
        ordering = self._get_ordering(request, view)

        if ordering:
            queryset = queryset.order_by(*ordering)

        return queryset

    def _get_ordering(
        self,
        request: Request,
        view: View,
    ) -> list[str]:
        """
        Get the ordering fields from request or view default.
        """
        ordering_param = request.query_params.get(self.ordering_param, "")

        if ordering_param:
            # Parse comma-separated ordering fields
            fields = [f.strip() for f in ordering_param.split(",")]
            return self._validate_ordering(fields, view)

        # Use default ordering from view
        default_ordering = getattr(view, "ordering", None)
        if default_ordering:
            if isinstance(default_ordering, str):
                return [default_ordering]
            return list(default_ordering)

        return []

    def _validate_ordering(
        self,
        fields: list[str],
        view: View,
    ) -> list[str]:
        """
        Validate ordering fields against allowed fields.
        """
        ordering_fields = getattr(view, "ordering_fields", None)

        # If ordering_fields is not specified, allow all fields
        if ordering_fields is None:
            return fields

        # If ordering_fields is "__all__", allow all model fields
        if ordering_fields == "__all__":
            return fields

        # Validate each field
        valid_fields = []
        allowed_fields = set(ordering_fields)

        for field in fields:
            # Strip leading '-' for descending order
            field_name = field.lstrip("-")

            if field_name in allowed_fields:
                valid_fields.append(field)

        return valid_fields

    def get_schema_operation_parameters(
        self, view: View
    ) -> list[dict[str, Any]]:
        """Return OpenAPI parameter for ordering."""
        ordering_fields = getattr(view, "ordering_fields", None)

        description = self.ordering_description
        if ordering_fields and ordering_fields != "__all__":
            fields_str = ", ".join(ordering_fields)
            description = f"{description} Allowed: {fields_str}"

        return [
            {
                "name": self.ordering_param,
                "in": "query",
                "required": False,
                "description": description,
                "schema": {"type": "string"},
            }
        ]
