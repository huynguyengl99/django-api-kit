"""
Debug middleware for django_api_kit framework.

Captures SQL queries and timing information for each request.
"""

import contextvars
import inspect
import linecache
import time
from collections.abc import Callable
from typing import Any

from django.conf import settings

from asgiref.sync import sync_to_async

from .store import QueryInfo, debug_store

# Context variable to store queries for the current request
_request_queries: contextvars.ContextVar[list[dict[str, Any]] | None] = (
    contextvars.ContextVar("request_queries", default=None)
)

# Context variable to store the request start time (for timeline offset calculation)
_request_start_time: contextvars.ContextVar[float | None] = (
    contextvars.ContextVar("request_start_time", default=None)
)

# Context variable to store the async calling context (captured before sync_to_async boundary)
_async_context_trace: contextvars.ContextVar[list[tuple[str, int, str, str]] | None] = (
    contextvars.ContextVar("async_context_trace", default=None)
)

# Modules to exclude from stack traces (framework internals)
# Filter out noise to show only application-relevant frames
HIDDEN_MODULES = (
    # Python internals
    "<string>",
    "multiprocessing",
    "asyncio",
    "socketserver",
    "threading",
    "concurrent.futures",
    # ASGI server internals
    "uvicorn",
    "daphne",
    "hypercorn",
    "gunicorn",
    # ASGI utilities
    "asgiref",
    # Django internals (not application code)
    "django.db.backends",
    "django.db.models.sql",
    "django.db.models.query",
    "django.core.handlers",
    "django.core.servers",
    "django.utils",
    # Filter our own debug module
    "django_api_kit.debug",
)


def _is_excluded_frame(frame: Any) -> bool:
    """Check if a frame should be excluded based on its module or path."""
    frame_module = frame.f_globals.get("__name__", "")
    filename = frame.f_code.co_filename

    if not isinstance(frame_module, str):
        return False

    # Check module-based exclusion
    if any(
        frame_module == excluded or frame_module.startswith(excluded + ".")
        for excluded in HIDDEN_MODULES
    ):
        return True

    # Exclude by file path - filter out site-packages and stdlib
    # BUT keep django_api_kit framework code (except debug module) for visibility
    if "django_api_kit" in filename and "debug" not in filename:
        return False  # Keep django_api_kit framework code

    if any(p in filename for p in (
        "/site-packages/",
        "/.venv/",
        "/lib/python",
        "<frozen",
        "<string>",
    )):
        return True

    return False


def _get_stack_trace(skip: int = 0) -> list[tuple[str, int, str, str]]:
    """
    Get a processed stack trace for the current call stack.

    Returns a list of tuples: (filename, line_no, func_name, source_line)
    """
    trace = []
    skip += 1  # Skip this function's frame

    frame = inspect.currentframe()
    # Skip the requested number of frames
    for _ in range(skip):
        if frame is not None:
            frame = frame.f_back

    while frame is not None:
        if not _is_excluded_frame(frame):
            filename = inspect.getsourcefile(frame) or frame.f_code.co_filename
            line_no = frame.f_lineno
            func_name = frame.f_code.co_name

            # Get the source line
            try:
                linecache.checkcache(filename)
                source_line = linecache.getline(filename, line_no).strip()
            except Exception:
                source_line = ""

            trace.append((filename, line_no, func_name, source_line))

        frame = frame.f_back

    # Reverse to show most recent call last
    trace.reverse()
    return trace


def _format_sql_with_params(sql: str, params: Any) -> str:
    """
    Interpolate params into SQL for display purposes.

    This is for debugging only - never execute interpolated SQL directly!
    """
    if params is None:
        return sql

    try:
        # Handle tuple/list params (positional %s placeholders)
        if isinstance(params, (tuple, list)):
            formatted_params = []
            for p in params:
                if p is None:
                    formatted_params.append("NULL")
                elif isinstance(p, str):
                    # Escape single quotes and wrap in quotes
                    escaped = p.replace("'", "''")
                    formatted_params.append(f"'{escaped}'")
                elif isinstance(p, bool):
                    formatted_params.append("true" if p else "false")
                elif isinstance(p, (int, float)):
                    formatted_params.append(str(p))
                else:
                    # For other types (datetime, etc.), convert to string
                    formatted_params.append(f"'{p}'")

            # Replace %s placeholders one by one
            result = sql
            for param in formatted_params:
                result = result.replace("%s", param, 1)
            return result

        # Handle dict params (named %(name)s placeholders)
        elif isinstance(params, dict):
            formatted = {}
            for k, v in params.items():
                if v is None:
                    formatted[k] = "NULL"
                elif isinstance(v, str):
                    escaped = v.replace("'", "''")
                    formatted[k] = f"'{escaped}'"
                elif isinstance(v, bool):
                    formatted[k] = "true" if v else "false"
                elif isinstance(v, (int, float)):
                    formatted[k] = str(v)
                else:
                    formatted[k] = f"'{v}'"
            return sql % formatted

    except Exception:
        # If interpolation fails, return original SQL
        pass

    return sql


def _query_wrapper(execute, sql, params, many, context):  # type: ignore[no-untyped-def]
    """Database instrumentation wrapper to capture queries with stack traces."""
    queries = _request_queries.get()
    if queries is None:
        # Not in a request context, just execute
        return execute(sql, params, many, context)

    start_time = time.perf_counter()

    # Calculate offset from request start for timeline positioning
    request_start = _request_start_time.get()
    start_offset = start_time - request_start if request_start else 0.0

    try:
        return execute(sql, params, many, context)
    finally:
        elapsed = time.perf_counter() - start_time

        # Get the immediate stack trace (sync context)
        sync_trace = _get_stack_trace(skip=1)

        # Get async context trace if available (captured before sync_to_async boundary)
        async_trace = _async_context_trace.get()

        # Combine: async context (if any) + sync trace
        # This gives us the full picture from async view to DB query
        if async_trace:
            # async_trace is already in call order (oldest first)
            # sync_trace is also in call order
            # Combine them, avoiding duplicates based on (filename, lineno)
            seen = {(f[0], f[1]) for f in sync_trace}
            combined = [f for f in async_trace if (f[0], f[1]) not in seen]
            combined.extend(sync_trace)
            stacktrace = combined
        else:
            stacktrace = sync_trace

        # Format SQL with actual param values for display
        display_sql = _format_sql_with_params(sql, params)

        queries.append(
            {
                "sql": display_sql,  # Formatted with values (for display & duplicate detection)
                "raw_sql": sql,  # Original with placeholders (for similar detection)
                "time": elapsed,
                "start_offset": start_offset,
                "stacktrace": stacktrace,
            }
        )


def setup_query_capture_sync() -> list[dict[str, Any]]:
    """Set up query capture for the current request (sync context)."""
    from django.db import connection

    queries: list[dict[str, Any]] = []
    _request_queries.set(queries)

    # Install the query wrapper
    connection.execute_wrappers.append(_query_wrapper)

    return queries


def teardown_query_capture_sync() -> list[dict[str, Any]]:
    """Tear down query capture and return captured queries (sync context)."""
    from django.db import connection

    # Remove our wrapper
    if _query_wrapper in connection.execute_wrappers:
        connection.execute_wrappers.remove(_query_wrapper)

    queries = _request_queries.get() or []
    _request_queries.set(None)

    return queries


# Async wrappers
setup_query_capture_async = sync_to_async(setup_query_capture_sync, thread_sensitive=True)
teardown_query_capture_async = sync_to_async(teardown_query_capture_sync, thread_sensitive=True)


def capture_async_context(skip: int = 1) -> None:
    """
    Capture the current async stack trace for later use by query wrapper.

    Call this before making ORM queries in async code to capture the
    calling location. This is necessary because async code runs in a
    different context than where the actual query executes (sync thread).

    Usage:
        from django_api_kit.debug import capture_async_context

        async def my_view(request):
            capture_async_context()
            items = await Item.objects.all()
            ...
    """
    trace = _get_stack_trace(skip=skip + 1)  # +1 to skip this function
    _async_context_trace.set(trace)


class DebugMiddleware:
    """
    ASGI middleware that captures debug information for each request.

    Adds X-Debug-Id header to responses for debug panel integration.
    """

    def __init__(self, app: Callable):
        self.app = app

    async def __call__(
        self, scope: dict[str, Any], receive: Callable, send: Callable
    ) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Check if debug is enabled
        if not settings.DEBUG:
            await self.app(scope, receive, send)
            return

        # Create debug data for this request
        method = scope.get("method", "GET")
        path = scope.get("path", "/")
        debug_data = debug_store.create(method, path)

        # Capture async context stack trace before processing
        # This will be available when queries are executed in sync threads
        async_trace = _get_stack_trace(skip=1)  # Skip this middleware frame
        _async_context_trace.set(async_trace)

        # Set up query capture and record request start time for timeline
        request_start_time = time.perf_counter()
        _request_start_time.set(request_start_time)
        await setup_query_capture_async()

        # Track response info
        response_status = 200

        async def capture_send(message: dict[str, Any]) -> None:
            nonlocal response_status

            if message["type"] == "http.response.start":
                response_status = message.get("status", 200)

                # Add debug ID header
                headers = list(message.get("headers", []))
                headers.append((b"x-debug-id", debug_data.id.encode()))

                await send(
                    {
                        "type": "http.response.start",
                        "status": response_status,
                        "headers": headers,
                    }
                )

            elif message["type"] == "http.response.body":
                await send(message)

        try:
            await self.app(scope, receive, capture_send)
        finally:
            # Capture final timing and queries
            debug_data.duration = time.perf_counter() - request_start_time
            debug_data.status_code = response_status

            # Get queries that were captured during this request
            queries = await teardown_query_capture_async()
            for q in queries:
                debug_data.queries.append(
                    QueryInfo(
                        sql=q["sql"],
                        raw_sql=q.get("raw_sql", q["sql"]),
                        time=q["time"],
                        start_offset=q.get("start_offset", 0.0),
                        stacktrace=q.get("stacktrace"),
                    )
                )

            # Clear context variables
            _async_context_trace.set(None)
            _request_start_time.set(None)

            # Store the debug data
            debug_store.store(debug_data)
