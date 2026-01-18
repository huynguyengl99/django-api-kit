"""
django_api_kit ViewSet classes.

Provides DRF-style ViewSets for building async APIs.
Pure ASGI implementation - no Django Channels dependency.
"""

from collections.abc import Sequence
from typing import Any, Generic, TypeVar

from django.db.models import Model, QuerySet

import msgspec
from asgiref.sync import sync_to_async

from ..exceptions import APIException, MethodNotAllowed, NotFound, ValidationError
from ..filters import BaseFilterBackend
from ..params import PathParams, QueryParams
from ..permissions import AllowAny, BasePermission
from ..request import Request
from ..resolvers import Resolver, execute_resolvers
from ..responses import Response, encode_json
from ..serializers import ModelSerializer, Serializer
from ..status import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
)
from .base import View

ModelT = TypeVar("ModelT", bound=Model)
OutputT = TypeVar("OutputT", bound=msgspec.Struct)
InputT = TypeVar("InputT", bound=msgspec.Struct)


class ViewSet(View):
    """
    Base ViewSet providing action-based routing.

    Unlike View, ViewSet maps to multiple URL patterns with different actions:
    - list: GET /items/
    - create: POST /items/
    - retrieve: GET /items/{pk}/
    - update: PUT /items/{pk}/
    - partial_update: PATCH /items/{pk}/
    - destroy: DELETE /items/{pk}/

    The router handles mapping URLs to actions.
    """

    # Action determined by router
    action: str | None = None

    # basename for URL generation
    basename: str | None = None

    # Path and query parameter classes
    path_params: type[PathParams] | None = None
    query_params: type[QueryParams] | None = None

    # Resolvers to execute before permissions
    resolvers: Sequence[type[Resolver]] = []

    async def handle(self, body: bytes) -> None:
        """
        Main entry point - parse params, execute resolvers, then dispatch.
        """
        if self._send is None:
            raise RuntimeError("View._send not set. View must be called via router.")

        # Create request object
        request = Request(self.scope, body)

        try:
            # Parse path and query params into typed objects
            await self.parse_params(request)

            # Execute resolvers to load domain objects
            await self.execute_resolvers(request)

            # Check permissions (can now use resolved objects from request.ctx)
            await self.check_permissions(request)

            # Dispatch to method handler
            response = await self.dispatch(request)

            # Send response
            await self.send_api_response(response)

        except APIException as exc:
            await self.send_error_response(exc)
        except Exception:
            await self.handle_exception()

    async def parse_params(self, request: Request) -> None:
        """
        Parse path and query parameters into typed objects.

        Stores results in request.ctx.path and request.ctx.query.
        """
        # Parse path params if defined
        if self.path_params is not None:
            request.ctx.path = self.path_params.from_dict(request.path_params)
        else:
            # Default empty path params
            request.ctx.path = PathParams()

        # Parse query params if defined
        if self.query_params is not None:
            request.ctx.query = self.query_params.from_dict(dict(request.query_params))
        else:
            # Default empty query params
            request.ctx.query = QueryParams()

    async def execute_resolvers(self, request: Request) -> None:
        """
        Execute resolvers in deterministic order.

        Resolvers load domain objects and store them in request.ctx.
        """
        if self.resolvers:
            await execute_resolvers(
                self.resolvers,
                request=request,
                path=request.ctx.path,
                query=request.ctx.query,
            )

    async def dispatch(self, request: Request) -> Response | Any:
        """
        Dispatch to the action handler instead of HTTP method.
        """
        if self.action is None:
            # Fall back to method-based dispatch
            return await super().dispatch(request)

        handler = getattr(self, self.action, None)
        if handler is None:
            raise MethodNotAllowed(request.method)

        return await handler(request)

    def get_serializer_class(self) -> type[Serializer[Any]] | None:
        """Return the serializer class for the current action."""
        return None

    def get_serializer(self, *args: Any, **kwargs: Any) -> Serializer[Any] | None:
        """Return a serializer instance."""
        serializer_class = self.get_serializer_class()
        if serializer_class is None:
            return None
        return serializer_class(*args, **kwargs)


class ModelViewSet(ViewSet, Generic[ModelT, OutputT]):
    """
    ViewSet for Django models with standard CRUD operations.

    Provides:
    - list: GET /items/ - list all items
    - create: POST /items/ - create a new item
    - retrieve: GET /items/{pk}/ - get a single item
    - update: PUT /items/{pk}/ - full update
    - partial_update: PATCH /items/{pk}/ - partial update
    - destroy: DELETE /items/{pk}/ - delete item

    Class attributes:
        queryset: Base QuerySet for the model
        output: Output msgspec Struct class
        input: Input msgspec Struct class (optional)
        serializer_class: Serializer class for output
        lookup_field: Field to use for lookups (default: 'pk')
        lookup_url_kwarg: URL parameter name (default: same as lookup_field)
    """

    queryset: QuerySet[ModelT]
    output: type[OutputT]
    input: type[InputT] | None = None
    serializer_class: type[ModelSerializer[ModelT, OutputT]] | None = None
    lookup_field: str = "pk"
    lookup_url_kwarg: str | None = None
    permission_classes: Sequence[type[BasePermission]] = [AllowAny]

    # Filtering
    filter_backends: Sequence[type[BaseFilterBackend]] = []
    search_fields: Sequence[str] | None = None
    ordering_fields: Sequence[str] | str | None = None
    ordering: Sequence[str] | str | None = None

    def get_queryset(self) -> QuerySet[ModelT]:
        """
        Return the queryset for this view.

        Override to add filtering, prefetching, etc.
        """
        return self.queryset.all()

    def filter_queryset(self, queryset: QuerySet[ModelT]) -> QuerySet[ModelT]:
        """
        Apply all filter backends to the queryset.

        Called automatically by list() action.
        """
        if not hasattr(self, "_request"):
            return queryset

        for backend_class in self.filter_backends:
            backend = backend_class()
            queryset = backend.filter_queryset(self._request, queryset, self)

        return queryset

    def get_object(self, pk: Any) -> QuerySet[ModelT]:
        """
        Return a queryset filtered to a single object.

        The actual .aget() call should be done by the action.
        """
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        return self.get_queryset().filter(**{self.lookup_field: pk})

    async def get_object_or_404(self, pk: Any) -> ModelT:
        """
        Get the object or raise NotFound.
        """
        # Capture stack trace for debug panel
        try:
            from ..debug.middleware import capture_async_context
            capture_async_context()
        except ImportError:
            pass

        try:
            return await self.get_object(pk).aget()
        except self.queryset.model.DoesNotExist:
            raise NotFound()

    def get_serializer_class(self) -> type[Serializer[OutputT]] | None:
        """Return the serializer class."""
        return self.serializer_class

    async def serialize_output(
        self, instance: ModelT | QuerySet[ModelT], many: bool = False
    ) -> bytes:
        """
        Serialize model instance(s) to JSON bytes.

        Uses the serializer if available, otherwise converts directly to output Struct.

        Note: _to_output is run inside sync_to_async to allow accessing related
        fields (ForeignKey, ManyToMany) without async issues. This is the
        async-native way to handle Django ORM lazy loading.
        """
        # Capture stack trace for debug panel
        try:
            from ..debug.middleware import capture_async_context
            capture_async_context()
        except ImportError:
            pass

        serializer_class = self.get_serializer_class()

        if serializer_class is not None:
            serializer = serializer_class(instance=instance, many=many)
            data = await serializer.serialize()
        # Direct conversion using output Struct
        # Run _to_output in sync context to handle ORM lazy loading
        elif many:
            if isinstance(instance, QuerySet):
                items = [item async for item in instance]
            else:
                items = list(instance)

            @sync_to_async
            def convert_all() -> list[OutputT]:
                return [self._to_output(item) for item in items]

            data = await convert_all()
        else:

            @sync_to_async
            def convert_one() -> OutputT:
                return self._to_output(instance)  # type: ignore

            data = await convert_one()

        return encode_json(data)

    def _to_output(self, obj: ModelT) -> OutputT:
        """
        Convert a model instance to output Struct.

        This method runs in a sync context (wrapped by sync_to_async),
        so you can safely access related fields like obj.author, obj.tags.all(), etc.

        Override this method to customize serialization.
        """
        fields = self.output.__struct_fields__
        data = {}
        for field in fields:
            if hasattr(obj, field):
                data[field] = getattr(obj, field)
        return self.output(**data)

    # Standard CRUD actions

    async def list(self, request: Request) -> Response:
        """List all items."""
        # Store request for filter_queryset to access
        self._request = request

        queryset = self.get_queryset()
        queryset = self.filter_queryset(queryset)
        body = await self.serialize_output(queryset, many=True)
        return Response(data=body, status=HTTP_200_OK)

    async def retrieve(self, request: Request) -> Response:
        """Retrieve a single item."""
        pk = request.path_params.get(self.lookup_url_kwarg or self.lookup_field)
        obj = await self.get_object_or_404(pk)
        await self.check_object_permissions(request, obj)
        body = await self.serialize_output(obj)
        return Response(data=body, status=HTTP_200_OK)

    async def create(self, request: Request) -> Response:
        """Create a new item."""
        if self.input is None:
            raise NotImplementedError("Set 'input' class attribute for create")

        # Validate input
        try:
            input_data = msgspec.convert(request.data, self.input)
        except msgspec.ValidationError as e:
            raise ValidationError(str(e))

        # Create model instance
        obj = await self.perform_create(input_data)
        body = await self.serialize_output(obj)
        return Response(data=body, status=HTTP_201_CREATED)

    async def perform_create(self, validated_data: InputT) -> ModelT:
        """
        Create and save a model instance.

        Override to customize creation logic.
        """
        # Capture stack trace for debug panel
        try:
            from ..debug.middleware import capture_async_context
            capture_async_context()
        except ImportError:
            pass

        # Convert Struct to dict
        data = {
            field: getattr(validated_data, field)
            for field in validated_data.__struct_fields__
        }
        return await self.queryset.model.objects.acreate(**data)

    async def update(self, request: Request) -> Response:
        """Full update of an item."""
        pk = request.path_params.get(self.lookup_url_kwarg or self.lookup_field)
        obj = await self.get_object_or_404(pk)
        await self.check_object_permissions(request, obj)

        if self.input is None:
            raise NotImplementedError("Set 'input' class attribute for update")

        try:
            input_data = msgspec.convert(request.data, self.input)
        except msgspec.ValidationError as e:
            raise ValidationError(str(e))

        obj = await self.perform_update(obj, input_data, partial=False)
        body = await self.serialize_output(obj)
        return Response(data=body, status=HTTP_200_OK)

    async def partial_update(self, request: Request) -> Response:
        """Partial update of an item."""
        pk = request.path_params.get(self.lookup_url_kwarg or self.lookup_field)
        obj = await self.get_object_or_404(pk)
        await self.check_object_permissions(request, obj)

        obj = await self.perform_update(obj, request.data, partial=True)
        body = await self.serialize_output(obj)
        return Response(data=body, status=HTTP_200_OK)

    async def perform_update(
        self, instance: ModelT, validated_data: InputT | dict[str, Any], partial: bool
    ) -> ModelT:
        """
        Update and save a model instance.

        Override to customize update logic.
        """
        # Capture stack trace for debug panel
        try:
            from ..debug.middleware import capture_async_context
            capture_async_context()
        except ImportError:
            pass

        if isinstance(validated_data, msgspec.Struct):
            data = {
                field: getattr(validated_data, field)
                for field in validated_data.__struct_fields__
            }
        else:
            data = validated_data

        for field, value in data.items():
            if hasattr(instance, field):
                setattr(instance, field, value)

        await instance.asave()
        return instance

    async def destroy(self, request: Request) -> Response:
        """Delete an item."""
        pk = request.path_params.get(self.lookup_url_kwarg or self.lookup_field)
        obj = await self.get_object_or_404(pk)
        await self.check_object_permissions(request, obj)
        await self.perform_destroy(obj)
        return Response(data=None, status=HTTP_204_NO_CONTENT)

    async def perform_destroy(self, instance: ModelT) -> None:
        """
        Delete a model instance.

        Override to customize deletion logic.
        """
        # Capture stack trace for debug panel
        try:
            from ..debug.middleware import capture_async_context
            capture_async_context()
        except ImportError:
            pass

        await instance.adelete()
