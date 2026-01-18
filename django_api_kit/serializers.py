"""
django_api_kit serializers.

Provides msgspec-based serialization for Django models.
"""

from typing import TYPE_CHECKING, Any, Generic, TypeVar

import msgspec
from asgiref.sync import sync_to_async

from .exceptions import ValidationError

if TYPE_CHECKING:
    from django.db.models import Model

T = TypeVar("T", bound=msgspec.Struct)
ModelT = TypeVar("ModelT", bound="Model")


class Serializer(Generic[T]):
    """
    Base serializer using msgspec Structs.

    Converts Django model instances to msgspec Struct instances.

    Usage:
        class ArticleOutput(msgspec.Struct):
            id: int
            title: str
            author_name: str

        class ArticleSerializer(Serializer[ArticleOutput]):
            output = ArticleOutput

            def to_output(self, instance: Article) -> ArticleOutput:
                return ArticleOutput(
                    id=instance.id,
                    title=instance.title,
                    author_name=instance.author.name,
                )
    """

    output: type[T]

    def __init__(
        self,
        instance: Any = None,
        many: bool = False,
        context: dict[str, Any] | None = None,
    ):
        self.instance = instance
        self.many = many
        self.context = context or {}

    def to_output(self, instance: Any) -> T:
        """
        Convert a single model instance to output Struct.

        Conversion priority:
        1. If output class has `from_model()` classmethod, use it (recommended)
        2. Otherwise, auto-map matching field names (basic cases only)

        Override this method to customize serialization.
        """
        if not hasattr(self, "output") or self.output is None:
            raise NotImplementedError("Set 'output' class attribute or override to_output()")

        # Prefer from_model() on output class if available
        if hasattr(self.output, "from_model"):
            return self.output.from_model(instance)

        # Fallback: auto-map matching field names
        fields = self.output.__struct_fields__
        data = {}
        for field in fields:
            if hasattr(instance, field):
                data[field] = getattr(instance, field)
        return self.output(**data)

    async def serialize(self) -> T | list[T]:
        """
        Serialize the instance(s) to msgspec Struct(s).

        Runs to_output in sync context to handle ORM lazy loading.
        """
        if self.many:
            return await self._serialize_many()
        return await self._serialize_one()

    async def _serialize_one(self) -> T:
        """Serialize a single instance."""

        @sync_to_async
        def convert() -> T:
            return self.to_output(self.instance)

        return await convert()

    async def _serialize_many(self) -> list[T]:
        """Serialize multiple instances."""
        if hasattr(self.instance, "__aiter__"):
            # Async queryset
            items = [item async for item in self.instance]
        elif hasattr(self.instance, "__iter__"):
            items = list(self.instance)
        else:
            items = [self.instance]

        @sync_to_async
        def convert_all() -> list[T]:
            return [self.to_output(item) for item in items]

        return await convert_all()


class ModelSerializer(Serializer[T], Generic[T, ModelT]):
    """
    Serializer for Django models.

    Extends Serializer with model-specific features.

    Usage:
        class ArticleOutput(msgspec.Struct):
            id: int
            title: str
            content: str

        class ArticleSerializer(ModelSerializer[ArticleOutput, Article]):
            output = ArticleOutput
            model = Article
    """

    model: type[ModelT]

    def to_output(self, instance: ModelT) -> T:
        """Convert model instance to output Struct."""
        return super().to_output(instance)


class InputSerializer(Generic[T]):
    """
    Input validation serializer using msgspec.

    Validates and converts request data to msgspec Struct.

    Usage:
        class ArticleInput(msgspec.Struct):
            title: str
            content: str

        class ArticleInputSerializer(InputSerializer[ArticleInput]):
            input = ArticleInput

        serializer = ArticleInputSerializer(data=request.data)
        validated = serializer.validate()
    """

    input: type[T]

    def __init__(self, data: dict[str, Any] | None = None):
        self.data = data or {}
        self._validated_data: T | None = None

    def validate(self) -> T:
        """
        Validate the input data and return a typed Struct.

        Raises ValidationError if validation fails.
        """
        if not hasattr(self, "input") or self.input is None:
            raise NotImplementedError("Set 'input' class attribute")

        try:
            self._validated_data = msgspec.convert(self.data, self.input)
            return self._validated_data
        except msgspec.ValidationError as e:
            raise ValidationError(str(e))

    @property
    def validated_data(self) -> T:
        """Return the validated data. Must call validate() first."""
        if self._validated_data is None:
            raise ValueError("Call validate() first")
        return self._validated_data
