"""
django_api_kit exceptions.

Provides DRF-compatible exception classes for API error handling.
"""

from typing import Any

import msgspec

from .status import (
    HTTP_400_BAD_REQUEST,
    HTTP_401_UNAUTHORIZED,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_405_METHOD_NOT_ALLOWED,
    HTTP_409_CONFLICT,
    HTTP_422_UNPROCESSABLE_ENTITY,
    HTTP_429_TOO_MANY_REQUESTS,
    HTTP_500_INTERNAL_SERVER_ERROR,
)


class APIException(Exception):
    """
    Base class for all API exceptions.
    """

    status_code: int = HTTP_500_INTERNAL_SERVER_ERROR
    default_detail: str = "A server error occurred."
    default_code: str = "error"

    def __init__(
        self,
        detail: str | dict[str, Any] | list[Any] | None = None,
        code: str | None = None,
    ):
        self.detail = detail if detail is not None else self.default_detail
        self.code = code if code is not None else self.default_code

    def __str__(self) -> str:
        return str(self.detail)


class ValidationError(APIException):
    """Raised when input validation fails."""

    status_code = HTTP_400_BAD_REQUEST
    default_detail = "Invalid input."
    default_code = "invalid"


class ParseError(APIException):
    """Raised when parsing request body fails."""

    status_code = HTTP_400_BAD_REQUEST
    default_detail = "Malformed request."
    default_code = "parse_error"


class AuthenticationFailed(APIException):
    """Raised when authentication fails."""

    status_code = HTTP_401_UNAUTHORIZED
    default_detail = "Incorrect authentication credentials."
    default_code = "authentication_failed"


class NotAuthenticated(APIException):
    """Raised when no authentication is provided."""

    status_code = HTTP_401_UNAUTHORIZED
    default_detail = "Authentication credentials were not provided."
    default_code = "not_authenticated"


class PermissionDenied(APIException):
    """Raised when the user doesn't have permission."""

    status_code = HTTP_403_FORBIDDEN
    default_detail = "You do not have permission to perform this action."
    default_code = "permission_denied"


class NotFound(APIException):
    """Raised when a resource is not found."""

    status_code = HTTP_404_NOT_FOUND
    default_detail = "Not found."
    default_code = "not_found"


class MethodNotAllowed(APIException):
    """Raised when HTTP method is not allowed."""

    status_code = HTTP_405_METHOD_NOT_ALLOWED
    default_detail = "Method not allowed."
    default_code = "method_not_allowed"

    def __init__(self, method: str, detail: str | None = None):
        if detail is None:
            detail = f"Method '{method}' not allowed."
        super().__init__(detail=detail)


class Conflict(APIException):
    """Raised when there's a conflict with existing data."""

    status_code = HTTP_409_CONFLICT
    default_detail = "Conflict with existing resource."
    default_code = "conflict"


class UnprocessableEntity(APIException):
    """Raised when request is well-formed but semantically invalid."""

    status_code = HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Unprocessable entity."
    default_code = "unprocessable_entity"


class Throttled(APIException):
    """Raised when request is throttled."""

    status_code = HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Request was throttled."
    default_code = "throttled"

    def __init__(self, wait: float | None = None, detail: str | None = None):
        self.wait = wait
        if detail is None and wait is not None:
            detail = f"Request was throttled. Expected available in {wait:.0f} seconds."
        super().__init__(detail=detail)


# Error response schema
class ErrorDetail(msgspec.Struct):
    """Standard error response structure."""

    detail: str
    code: str


class ErrorResponse(msgspec.Struct):
    """Standard error response wrapper."""

    error: ErrorDetail
