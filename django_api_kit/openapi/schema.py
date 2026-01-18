"""
Convert msgspec Structs to JSON Schema for OpenAPI.
"""

import datetime
from typing import Any, Union, get_args, get_origin
from uuid import UUID

import msgspec


def msgspec_to_json_schema(struct_type: type[msgspec.Struct]) -> dict[str, Any]:
    """
    Convert a msgspec Struct to JSON Schema.

    Args:
        struct_type: A msgspec.Struct subclass

    Returns:
        JSON Schema dict compatible with OpenAPI 3.1
    """
    schema: dict[str, Any] = {
        "type": "object",
        "title": struct_type.__name__,
        "properties": {},
        "required": [],
    }

    # Get struct fields info
    fields_info = msgspec.structs.fields(struct_type)

    for field in fields_info:
        field_schema = _type_to_schema(field.type)
        schema["properties"][field.name] = field_schema

        # Check if field is required (no default value)
        if field.default is msgspec.NODEFAULT and field.default_factory is msgspec.NODEFAULT:
            schema["required"].append(field.name)

    if not schema["required"]:
        del schema["required"]

    return schema


def _type_to_schema(type_hint: Any) -> dict[str, Any]:
    """Convert a Python type hint to JSON Schema."""
    # Handle None/NoneType
    if type_hint is type(None):
        return {"type": "null"}

    # Handle basic types
    if type_hint is str:
        return {"type": "string"}
    if type_hint is int:
        return {"type": "integer"}
    if type_hint is float:
        return {"type": "number"}
    if type_hint is bool:
        return {"type": "boolean"}
    if type_hint is bytes:
        return {"type": "string", "format": "binary"}

    # Handle datetime types
    if type_hint is datetime.datetime:
        return {"type": "string", "format": "date-time"}
    if type_hint is datetime.date:
        return {"type": "string", "format": "date"}
    if type_hint is datetime.time:
        return {"type": "string", "format": "time"}

    # Handle UUID
    if type_hint is UUID:
        return {"type": "string", "format": "uuid"}

    # Handle generic types
    origin = get_origin(type_hint)
    args = get_args(type_hint)

    # Handle Optional (Union with None)
    if origin is Union:
        # Filter out NoneType
        non_none_args = [arg for arg in args if arg is not type(None)]
        if len(non_none_args) == 1:
            # Optional[X] -> nullable X
            inner_schema = _type_to_schema(non_none_args[0])
            return {**inner_schema, "nullable": True}
        else:
            # Union of multiple types
            return {"oneOf": [_type_to_schema(arg) for arg in args]}

    # Handle list/List
    if origin is list:
        if args:
            return {"type": "array", "items": _type_to_schema(args[0])}
        return {"type": "array"}

    # Handle dict/Dict
    if origin is dict:
        if len(args) >= 2:
            return {
                "type": "object",
                "additionalProperties": _type_to_schema(args[1]),
            }
        return {"type": "object"}

    # Handle tuple
    if origin is tuple:
        if args:
            return {
                "type": "array",
                "items": [_type_to_schema(arg) for arg in args],
                "minItems": len(args),
                "maxItems": len(args),
            }
        return {"type": "array"}

    # Handle msgspec.Struct (nested)
    if isinstance(type_hint, type) and issubclass(type_hint, msgspec.Struct):
        return {"$ref": f"#/components/schemas/{type_hint.__name__}"}

    # Handle Any
    if type_hint is Any:
        return {}

    # Default fallback
    return {"type": "string"}


def collect_struct_schemas(
    *struct_types: type[msgspec.Struct],
) -> dict[str, dict[str, Any]]:
    """
    Collect JSON schemas for multiple msgspec Structs.

    Recursively finds nested Structs and includes them.

    Returns:
        Dict mapping struct names to their JSON schemas
    """
    schemas: dict[str, dict[str, Any]] = {}
    to_process = list(struct_types)
    processed: set[type] = set()

    while to_process:
        struct_type = to_process.pop()
        if struct_type in processed:
            continue

        processed.add(struct_type)
        schema = msgspec_to_json_schema(struct_type)
        schemas[struct_type.__name__] = schema

        # Find nested structs
        fields_info = msgspec.structs.fields(struct_type)
        for field in fields_info:
            nested = _find_nested_structs(field.type)
            for nested_type in nested:
                if nested_type not in processed:
                    to_process.append(nested_type)

    return schemas


def _find_nested_structs(type_hint: Any) -> list[type[msgspec.Struct]]:
    """Find all msgspec.Struct types referenced in a type hint."""
    structs: list[type[msgspec.Struct]] = []

    if isinstance(type_hint, type) and issubclass(type_hint, msgspec.Struct):
        structs.append(type_hint)
        return structs

    origin = get_origin(type_hint)
    args = get_args(type_hint)

    if args:
        for arg in args:
            structs.extend(_find_nested_structs(arg))

    return structs
