"""
django_api_kit response utilities.

Provides response classes and JSON encoding using msgspec.
"""

from typing import Any, TypeVar

import msgspec

from .status import HTTP_200_OK, HTTP_204_NO_CONTENT

T = TypeVar("T")

# Global msgspec encoder for JSON
_json_encoder = msgspec.json.Encoder()
_json_decoder = msgspec.json.Decoder()


def encode_json(data: Any) -> bytes:
    """Encode data to JSON bytes using msgspec."""
    return _json_encoder.encode(data)


def decode_json(data: bytes, type_: type[T] | None = None) -> T | Any:
    """Decode JSON bytes using msgspec."""
    if type_ is not None:
        decoder = msgspec.json.Decoder(type_)
        return decoder.decode(data)
    return _json_decoder.decode(data)


class Response:
    """
    ASGI response wrapper.

    Attributes:
        data: Response data (will be JSON encoded)
        status_code: HTTP status code
        headers: Additional response headers
        content_type: Response content type
    """

    def __init__(
        self,
        data: Any = None,
        status: int = HTTP_200_OK,
        headers: dict[str, str] | None = None,
        content_type: str = "application/json",
    ):
        self.data = data
        self.status_code = status
        self._headers = headers or {}
        self.content_type = content_type

    @property
    def body(self) -> bytes:
        """Serialize the response data to bytes."""
        if self.data is None:
            return b""
        if isinstance(self.data, bytes):
            return self.data
        if isinstance(self.data, str):
            return self.data.encode("utf-8")
        return encode_json(self.data)

    @property
    def headers(self) -> list[tuple[bytes, bytes]]:
        """Return headers in ASGI format."""
        body = self.body
        headers = [
            (b"content-type", self.content_type.encode("utf-8")),
            (b"content-length", str(len(body)).encode("utf-8")),
        ]
        for key, value in self._headers.items():
            headers.append((key.encode("utf-8"), value.encode("utf-8")))
        return headers

    def set_header(self, key: str, value: str) -> "Response":
        """Set a response header."""
        self._headers[key] = value
        return self


class JSONResponse(Response):
    """JSON response with explicit content-type."""

    def __init__(
        self,
        data: Any = None,
        status: int = HTTP_200_OK,
        headers: dict[str, str] | None = None,
    ):
        super().__init__(data=data, status=status, headers=headers)


class EmptyResponse(Response):
    """Empty response (204 No Content)."""

    def __init__(self, headers: dict[str, str] | None = None):
        super().__init__(data=None, status=HTTP_204_NO_CONTENT, headers=headers)


class StreamingResponse:
    """
    Streaming response for large data or server-sent events.
    """

    def __init__(
        self,
        content: Any,
        status: int = HTTP_200_OK,
        headers: dict[str, str] | None = None,
        content_type: str = "application/octet-stream",
    ):
        self.content = content
        self.status_code = status
        self._headers = headers or {}
        self.content_type = content_type

    @property
    def headers(self) -> list[tuple[bytes, bytes]]:
        """Return headers in ASGI format (without content-length for streaming)."""
        headers = [
            (b"content-type", self.content_type.encode("utf-8")),
        ]
        for key, value in self._headers.items():
            headers.append((key.encode("utf-8"), value.encode("utf-8")))
        return headers
