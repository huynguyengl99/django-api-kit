"""
Path and Query parameter handling using msgspec for type-safe parsing.

These classes provide:
- Type-safe parameter parsing
- Automatic validation
- Fast parsing with msgspec
- Auto-documentation friendly
"""

from typing import Any, get_args, get_origin
import msgspec
from msgspec import ValidationError


__all__ = ["PathParams", "QueryParams"]


def _convert_str_to_type(value: str, target_type: type) -> Any:
    """
    Convert a string value to the target type.

    Args:
        value: String value to convert
        target_type: Target type to convert to

    Returns:
        Converted value

    Raises:
        ValueError: If conversion fails
    """
    # Handle None/Optional types
    origin = get_origin(target_type)
    if origin is type(None):  # type: ignore
        if value == "" or value is None:
            return None
        return value

    # For Union types (e.g., str | None), try each type
    if origin is type(...) or str(origin) == "typing.Union":
        args = get_args(target_type)
        for arg in args:
            if arg is type(None):  # type: ignore
                continue
            try:
                return _convert_str_to_type(value, arg)
            except (ValueError, TypeError):
                continue
        raise ValueError(f"Cannot convert {value!r} to any of {args}")

    # Handle basic types
    if target_type is bool or target_type == bool:
        # Handle boolean conversion from query strings
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            lower_val = value.lower()
            if lower_val in ("true", "1", "yes", "on"):
                return True
            if lower_val in ("false", "0", "no", "off", ""):
                return False
        raise ValueError(f"Cannot convert {value!r} to bool")

    if target_type is int or target_type == int:
        return int(value)

    if target_type is float or target_type == float:
        return float(value)

    if target_type is str or target_type == str:
        return str(value)

    # Fallback: return as-is
    return value


class PathParams(msgspec.Struct):
    """
    Base class for typed path parameters.

    Example:
        class ArticlePath(PathParams):
            article_id: int

        # In ViewSet:
        path_params = ArticlePath

        # Framework will parse:
        request.ctx.path = ArticlePath(article_id=123)
    """

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PathParams":
        """
        Parse path parameters from router-extracted dict.

        Args:
            data: Dictionary of path parameters from URL pattern

        Returns:
            Typed PathParams instance

        Raises:
            ValidationError: If parameters don't match schema
        """
        try:
            # Get field types from annotations
            annotations = getattr(cls, "__annotations__", {})
            converted_data = {}

            for field_name in cls.__struct_fields__:
                if field_name in data:
                    value = data[field_name]
                    field_type = annotations.get(field_name, str)

                    # Convert string values to proper types
                    if isinstance(value, str) and field_type not in (str, Any):
                        converted_data[field_name] = _convert_str_to_type(
                            value, field_type
                        )
                    else:
                        converted_data[field_name] = value

            # Use msgspec to construct the struct with converted values
            return cls(**converted_data)
        except (ValidationError, TypeError, ValueError) as e:
            raise ValidationError(f"Invalid path parameters: {e}") from e


class QueryParams(msgspec.Struct):
    """
    Base class for typed query parameters.

    Example:
        class ArticleQuery(QueryParams):
            search: str = ""
            limit: int = 10
            include_draft: bool = False

        # In ViewSet:
        query_params = ArticleQuery

        # Framework will parse:
        request.ctx.query = ArticleQuery(search="", limit=10, include_draft=False)
    """

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "QueryParams":
        """
        Parse query parameters from request query string.

        Args:
            data: Dictionary of query parameters

        Returns:
            Typed QueryParams instance

        Raises:
            ValidationError: If parameters don't match schema
        """
        try:
            # QueryDict may have lists for repeated params, get first value
            cleaned_data = {}
            for key, value in data.items():
                if isinstance(value, list) and len(value) > 0:
                    cleaned_data[key] = value[0]
                else:
                    cleaned_data[key] = value

            # Get field types from annotations
            annotations = getattr(cls, "__annotations__", {})
            converted_data = {}

            for field_name in cls.__struct_fields__:
                if field_name in cleaned_data:
                    value = cleaned_data[field_name]
                    field_type = annotations.get(field_name, str)

                    # Convert string values to proper types
                    if isinstance(value, str) and field_type not in (str, Any):
                        converted_data[field_name] = _convert_str_to_type(
                            value, field_type
                        )
                    else:
                        converted_data[field_name] = value

            # Use msgspec to construct the struct with converted values
            return cls(**converted_data)
        except (ValidationError, TypeError, ValueError) as e:
            raise ValidationError(f"Invalid query parameters: {e}") from e
