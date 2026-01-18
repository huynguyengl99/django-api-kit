"""
django_api_kit pagination classes.

Provides DRF-compatible pagination for querysets.
"""

from typing import Any, Generic, TypeVar

from django.db.models import QuerySet

import msgspec

from .request import Request

T = TypeVar("T")


class BasePagination:
    """
    Base class for pagination.

    Subclass and implement the paginate_queryset and get_paginated_response methods.
    """

    async def paginate_queryset(
        self, queryset: QuerySet[Any], request: Request
    ) -> list[Any]:
        """
        Paginate the queryset and return a list of items.
        """
        raise NotImplementedError

    def get_paginated_response(self, data: list[Any]) -> dict[str, Any]:
        """
        Return a paginated response structure.
        """
        raise NotImplementedError


class LimitOffsetPagination(BasePagination):
    """
    Limit/offset style pagination.

    Usage:
        ?limit=10&offset=20

    Configuration attributes:
        default_limit: Default number of items per page
        max_limit: Maximum allowed limit
        limit_query_param: Query parameter name for limit
        offset_query_param: Query parameter name for offset
    """

    default_limit = 20
    max_limit = 100
    limit_query_param = "limit"
    offset_query_param = "offset"

    def __init__(self) -> None:
        self.limit: int = self.default_limit
        self.offset: int = 0
        self.count: int = 0

    async def paginate_queryset(
        self, queryset: QuerySet[Any], request: Request
    ) -> list[Any]:
        """
        Paginate using limit/offset.
        """
        # Parse limit
        limit_str = request.query_param(self.limit_query_param)
        if limit_str:
            try:
                self.limit = min(int(limit_str), self.max_limit)
            except ValueError:
                self.limit = self.default_limit
        else:
            self.limit = self.default_limit

        # Parse offset
        offset_str = request.query_param(self.offset_query_param)
        if offset_str:
            try:
                self.offset = max(0, int(offset_str))
            except ValueError:
                self.offset = 0
        else:
            self.offset = 0

        # Get count
        self.count = await queryset.acount()

        # Get paginated items
        items = [
            item
            async for item in queryset[self.offset : self.offset + self.limit]
        ]
        return items

    def get_paginated_response(self, data: list[Any]) -> dict[str, Any]:
        """
        Return paginated response with count, next, previous.
        """
        return {
            "count": self.count,
            "limit": self.limit,
            "offset": self.offset,
            "results": data,
        }


class PageNumberPagination(BasePagination):
    """
    Page number style pagination.

    Usage:
        ?page=2&page_size=10

    Configuration attributes:
        page_size: Default page size
        max_page_size: Maximum allowed page size
        page_query_param: Query parameter name for page number
        page_size_query_param: Query parameter name for page size
    """

    page_size = 20
    max_page_size = 100
    page_query_param = "page"
    page_size_query_param = "page_size"

    def __init__(self) -> None:
        self.page: int = 1
        self._page_size: int = self.page_size
        self.count: int = 0

    async def paginate_queryset(
        self, queryset: QuerySet[Any], request: Request
    ) -> list[Any]:
        """
        Paginate using page numbers.
        """
        # Parse page number
        page_str = request.query_param(self.page_query_param)
        if page_str:
            try:
                self.page = max(1, int(page_str))
            except ValueError:
                self.page = 1
        else:
            self.page = 1

        # Parse page size
        size_str = request.query_param(self.page_size_query_param)
        if size_str:
            try:
                self._page_size = min(int(size_str), self.max_page_size)
            except ValueError:
                self._page_size = self.page_size
        else:
            self._page_size = self.page_size

        # Get count
        self.count = await queryset.acount()

        # Calculate offset
        offset = (self.page - 1) * self._page_size

        # Get paginated items
        items = [
            item
            async for item in queryset[offset : offset + self._page_size]
        ]
        return items

    def get_paginated_response(self, data: list[Any]) -> dict[str, Any]:
        """
        Return paginated response with count, page info.
        """
        total_pages = (self.count + self._page_size - 1) // self._page_size
        return {
            "count": self.count,
            "page": self.page,
            "page_size": self._page_size,
            "total_pages": total_pages,
            "results": data,
        }


# Response structures
class PaginatedResponse(msgspec.Struct, Generic[T]):
    """Generic paginated response structure."""

    count: int
    results: list[T]


class LimitOffsetResponse(PaginatedResponse[T]):
    """Limit/offset paginated response."""

    limit: int
    offset: int


class PageNumberResponse(PaginatedResponse[T]):
    """Page number paginated response."""

    page: int
    page_size: int
    total_pages: int
