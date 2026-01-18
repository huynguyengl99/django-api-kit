"""
django_api_kit - Async-first, ASGI-native API framework for Django.

A modern, async-first REST/API framework for Django.
Keeps Django ORM + admin, removes DRF overhead, and provides
predictable, high-performance ASGI APIs using msgspec.

Usage:
    from django_api_kit import Router, View, ViewSet, ModelViewSet
    from django_api_kit import Request, Response
    from django_api_kit import permissions, status
    from django_api_kit.serializers import Serializer, ModelSerializer

Example:
    router = Router()

    @router.get("/health")
    async def health_check(request: Request) -> Response:
        return Response(data={"status": "ok"})

    @router.viewset("/articles")
    class ArticleViewSet(ModelViewSet):
        queryset = Article.objects.all()
        output = ArticleOut
"""

# Request/Response
# Application
from .app import DjangoAPI, DjangoAPIApplication

# Authentication
from .authentication import (
    BaseAuthentication,
    BearerAuthentication,
    HeaderAuthentication,
    SessionAuthentication,
    TokenAuthentication,
)

# Exceptions
from .exceptions import (
    APIException,
    AuthenticationFailed,
    Conflict,
    MethodNotAllowed,
    NotAuthenticated,
    NotFound,
    ParseError,
    PermissionDenied,
    Throttled,
    UnprocessableEntity,
    ValidationError,
)

# Filters
from .filters import (
    BaseFilterBackend,
    OrderingFilter,
    SearchFilter,
)

# Middleware
from .middleware import (
    BaseMiddleware,
    CORSMiddleware,
    TimingMiddleware,
)

# Pagination
from .pagination import (
    BasePagination,
    LimitOffsetPagination,
    PageNumberPagination,
)

# Params and Resolvers
from .params import PathParams, QueryParams
from .resolvers import Resolver

# Permissions
from .permissions import (
    AllowAny,
    BasePermission,
    DenyAll,
    IsAdminUser,
    IsAuthenticated,
    IsAuthenticatedOrReadOnly,
)
from .request import Request, create_request
from .responses import (
    EmptyResponse,
    JSONResponse,
    Response,
    StreamingResponse,
    decode_json,
    encode_json,
)

# Router
from .router import Route, Router, RouterApplication

# Serializers
from .serializers import InputSerializer, ModelSerializer, Serializer

# Status codes
from .status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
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

# Views
from .views import ModelViewSet, View, ViewSet

__version__ = "0.1.0"

__all__ = [
    # Version
    "__version__",
    # Application
    "DjangoAPI",
    "DjangoAPIApplication",
    # Request/Response
    "Request",
    "create_request",
    "Response",
    "JSONResponse",
    "EmptyResponse",
    "StreamingResponse",
    "encode_json",
    "decode_json",
    # Views
    "View",
    "ViewSet",
    "ModelViewSet",
    # Router
    "Router",
    "RouterApplication",
    "Route",
    # Serializers
    "Serializer",
    "ModelSerializer",
    "InputSerializer",
    # Permissions
    "BasePermission",
    "AllowAny",
    "IsAuthenticated",
    "IsAdminUser",
    "IsAuthenticatedOrReadOnly",
    "DenyAll",
    # Authentication
    "BaseAuthentication",
    "SessionAuthentication",
    "TokenAuthentication",
    "BearerAuthentication",
    "HeaderAuthentication",
    # Pagination
    "BasePagination",
    "LimitOffsetPagination",
    "PageNumberPagination",
    # Params and Resolvers
    "PathParams",
    "QueryParams",
    "Resolver",
    # Exceptions
    "APIException",
    "ValidationError",
    "ParseError",
    "AuthenticationFailed",
    "NotAuthenticated",
    "PermissionDenied",
    "NotFound",
    "MethodNotAllowed",
    "Conflict",
    "UnprocessableEntity",
    "Throttled",
    # Filters
    "BaseFilterBackend",
    "SearchFilter",
    "OrderingFilter",
    # Middleware
    "BaseMiddleware",
    "CORSMiddleware",
    "TimingMiddleware",
    # Status codes
    "HTTP_200_OK",
    "HTTP_201_CREATED",
    "HTTP_204_NO_CONTENT",
    "HTTP_400_BAD_REQUEST",
    "HTTP_401_UNAUTHORIZED",
    "HTTP_403_FORBIDDEN",
    "HTTP_404_NOT_FOUND",
    "HTTP_405_METHOD_NOT_ALLOWED",
    "HTTP_409_CONFLICT",
    "HTTP_422_UNPROCESSABLE_ENTITY",
    "HTTP_429_TOO_MANY_REQUESTS",
    "HTTP_500_INTERNAL_SERVER_ERROR",
]
