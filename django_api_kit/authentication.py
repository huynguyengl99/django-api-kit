"""
django_api_kit authentication backends.

Provides async authentication for API views.
"""
from typing import Any

from django.contrib.auth.models import AbstractUser

from asgiref.sync import sync_to_async

from .exceptions import AuthenticationFailed
from .request import Request

# Type alias for auth result
AuthResult = tuple[Any, Any] | None


class BaseAuthentication:
    """
    Base class for authentication backends.

    Subclass and implement the authenticate method.
    """

    async def authenticate(self, request: Request) -> AuthResult:
        """
        Authenticate the request and return a (user, auth) tuple.

        Return None if authentication is not attempted.
        Raise AuthenticationFailed if credentials are invalid.
        """
        raise NotImplementedError

    def get_auth_header(self, request: Request) -> bytes:
        """
        Get the Authorization header from the request.
        """
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if isinstance(auth_header, str):
            return auth_header.encode()
        return auth_header


class SessionAuthentication(BaseAuthentication):
    """
    Session-based authentication.

    Uses Django's session framework to authenticate requests.
    """

    async def authenticate(self, request: Request) -> AuthResult:
        """
        Authenticate using Django session.
        """
        user = await self._get_user(request)
        if user is None or not user.is_authenticated:
            return None
        return (user, None)

    @sync_to_async
    def _get_user(self, request: Request) -> AbstractUser | None:
        """Get the user from the session."""
        # Django's auth middleware sets request.user
        return getattr(request, "user", None)


class TokenAuthentication(BaseAuthentication):
    """
    Token-based authentication.

    Clients should authenticate by passing the token key in the
    "Authorization" HTTP header, prepended with the string "Token ".

    Example:
        Authorization: Token 9944b09199c62bcf9418ad846dd0e4bbdfc6ee4b
    """

    keyword = "Token"
    model = None  # Set to your Token model

    async def authenticate(self, request: Request) -> AuthResult:
        """
        Authenticate using token.
        """
        auth_header = self.get_auth_header(request)
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2:
            return None

        keyword, key = parts
        if keyword.decode().lower() != self.keyword.lower():
            return None

        return await self._authenticate_credentials(key.decode())

    async def _authenticate_credentials(self, key: str) -> AuthResult:
        """
        Validate the token and return user.
        """
        if self.model is None:
            raise NotImplementedError("Set 'model' to your Token model")

        try:
            token = await self.model.objects.select_related("user").aget(key=key)
        except self.model.DoesNotExist:
            raise AuthenticationFailed("Invalid token.")

        if not token.user.is_active:
            raise AuthenticationFailed("User inactive or deleted.")

        return (token.user, token)


class BearerAuthentication(TokenAuthentication):
    """
    Bearer token authentication.

    Same as TokenAuthentication but uses "Bearer" keyword.

    Example:
        Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
    """

    keyword = "Bearer"


class HeaderAuthentication(BaseAuthentication):
    """
    Custom header-based authentication.

    Authenticate using a custom HTTP header (e.g., X-API-Key).
    """

    header_name = "X-API-Key"

    async def authenticate(self, request: Request) -> AuthResult:
        """
        Authenticate using custom header.
        """
        # Convert header name to Django META format
        meta_name = f"HTTP_{self.header_name.upper().replace('-', '_')}"
        api_key = request.META.get(meta_name)

        if not api_key:
            return None

        return await self._authenticate_credentials(api_key)

    async def _authenticate_credentials(self, api_key: str) -> AuthResult:
        """
        Validate the API key and return user.

        Override this method to implement your validation logic.
        """
        raise NotImplementedError("Override _authenticate_credentials")
