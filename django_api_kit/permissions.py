"""
django_api_kit permission classes.

Provides DRF-compatible permission checking for async views.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .request import Request
    from .views.base import View


class BasePermission:
    """
    Base class for all permission classes.

    Subclass and implement has_permission and/or has_object_permission.
    """

    async def has_permission(self, request: Request, view: View) -> bool:
        """
        Check if the request has permission to proceed.

        Return True to allow, False to deny.
        Default implementation allows all requests.
        """
        return True

    async def has_object_permission(
        self, request: Request, view: View, obj: Any
    ) -> bool:
        """
        Check if the request has permission for a specific object.

        Return True to allow, False to deny.
        Default implementation allows all requests.
        """
        return True


class AllowAny(BasePermission):
    """
    Allow any access.

    This is the default permission if none is specified.
    """

    async def has_permission(self, request: Request, view: View) -> bool:  # noqa: ARG002
        return True


class IsAuthenticated(BasePermission):
    """
    Only allow authenticated users.
    """

    async def has_permission(self, request: Request, view: View) -> bool:  # noqa: ARG002
        return request.user is not None and request.user.is_authenticated


class IsAdminUser(BasePermission):
    """
    Only allow admin/staff users.
    """

    async def has_permission(self, request: Request, view: View) -> bool:  # noqa: ARG002
        return (
            request.user is not None
            and request.user.is_authenticated
            and request.user.is_staff
        )


class IsAuthenticatedOrReadOnly(BasePermission):
    """
    Allow authenticated users or read-only access.
    """

    SAFE_METHODS = ("GET", "HEAD", "OPTIONS")

    async def has_permission(self, request: Request, view: View) -> bool:  # noqa: ARG002
        if request.method in self.SAFE_METHODS:
            return True
        return request.user is not None and request.user.is_authenticated


class DenyAll(BasePermission):
    """
    Deny all access.

    Useful for testing or as a placeholder.
    """

    async def has_permission(self, request: Request, view: View) -> bool:  # noqa: ARG002
        return False
