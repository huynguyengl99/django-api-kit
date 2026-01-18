"""
Debug views for django_api_kit framework.

Provides endpoints to retrieve debug data, execute SELECT and EXPLAIN queries.
"""

from typing import Any

from django.conf import settings

from asgiref.sync import sync_to_async

from ..request import Request
from ..responses import Response
from ..views.base import View
from .store import debug_store


class DebugDataView(View):
    """View to retrieve debug data by ID."""

    async def get(self, request: Request) -> Response:
        """Get debug data for a specific request."""
        debug_id = request.query_params.get("id")

        if debug_id:
            data = debug_store.get(debug_id)
        else:
            # Get latest if no ID specified
            data = debug_store.get_latest()

        if data is None:
            return Response(
                data={"error": "Debug data not found"},
                status=404,
            )

        return Response(data=data.to_dict())


class DebugHistoryView(View):
    """View to retrieve debug history."""

    async def get(self, request: Request) -> Response:
        """Get recent debug history."""
        limit = int(request.query_params.get("limit", "10"))
        history = debug_store.get_history(limit=limit)
        return Response(data={"requests": history})


def execute_sql_sync(sql: str) -> dict[str, Any]:
    """Execute a SELECT query and return results (sync)."""
    from django.db import connection

    with connection.cursor() as cursor:
        cursor.execute(sql)
        columns = [col[0] for col in cursor.description] if cursor.description else []
        rows = cursor.fetchall()

    return {
        "columns": columns,
        "rows": [list(row) for row in rows],
        "row_count": len(rows),
    }


def execute_explain_sync(sql: str) -> dict[str, Any]:
    """Execute EXPLAIN ANALYZE on a query (sync)."""
    from django.db import connection

    # Determine the explain command based on database backend
    vendor = connection.vendor
    if vendor == "postgresql":
        explain_sql = f"EXPLAIN ANALYZE {sql}"
    elif vendor == "mysql":
        explain_sql = f"EXPLAIN {sql}"
    elif vendor == "sqlite":
        explain_sql = f"EXPLAIN QUERY PLAN {sql}"
    else:
        explain_sql = f"EXPLAIN {sql}"

    with connection.cursor() as cursor:
        cursor.execute(explain_sql)
        columns = [col[0] for col in cursor.description] if cursor.description else []
        rows = cursor.fetchall()

    # Format the explain output
    if vendor == "postgresql":
        # PostgreSQL returns text rows
        plan_lines = [row[0] if len(row) == 1 else " | ".join(str(c) for c in row) for row in rows]
        plan = "\n".join(plan_lines)
    elif vendor == "sqlite":
        # SQLite EXPLAIN QUERY PLAN returns id, parent, notused, detail
        plan_lines = []
        for row in rows:
            if len(row) >= 4:
                indent = "  " * (row[1] if row[1] else 0)
                plan_lines.append(f"{indent}{row[3]}")
            else:
                plan_lines.append(" | ".join(str(c) for c in row))
        plan = "\n".join(plan_lines)
    else:
        plan = "\n".join(" | ".join(str(c) for c in row) for row in rows)

    return {
        "plan": plan,
        "columns": columns,
        "rows": [list(row) for row in rows],
    }


class DebugSelectView(View):
    """Execute a SELECT query and return results."""

    async def post(self, request: Request) -> Response:
        """Execute SQL and return results."""
        if not settings.DEBUG:
            return Response(
                data={"error": "Only available in DEBUG mode"},
                status=403,
            )

        data = request.data
        sql = data.get("sql") if isinstance(data, dict) else None

        if not sql:
            return Response(
                data={"error": "SQL query required"},
                status=400,
            )

        # Only allow SELECT queries for safety
        sql_upper = sql.strip().upper()
        if not sql_upper.startswith("SELECT"):
            return Response(
                data={"error": "Only SELECT queries allowed"},
                status=400,
            )

        try:
            result = await sync_to_async(execute_sql_sync, thread_sensitive=True)(sql)
            return Response(data=result)
        except Exception as e:
            return Response(
                data={"error": str(e)},
                status=500,
            )


class DebugExplainView(View):
    """Execute EXPLAIN on a query and return the plan."""

    async def post(self, request: Request) -> Response:
        """Execute EXPLAIN and return query plan."""
        if not settings.DEBUG:
            return Response(
                data={"error": "Only available in DEBUG mode"},
                status=403,
            )

        data = request.data
        sql = data.get("sql") if isinstance(data, dict) else None

        if not sql:
            return Response(
                data={"error": "SQL query required"},
                status=400,
            )

        # Only allow SELECT queries for safety
        sql_upper = sql.strip().upper()
        if not sql_upper.startswith("SELECT"):
            return Response(
                data={"error": "Only SELECT queries allowed"},
                status=400,
            )

        try:
            result = await sync_to_async(execute_explain_sync, thread_sensitive=True)(sql)
            return Response(data=result)
        except Exception as e:
            return Response(
                data={"error": str(e)},
                status=500,
            )


def register_debug_routes(api: "DjangoAPI") -> None:  # type: ignore[name-defined]
    """Register debug routes on the API."""
    if not settings.DEBUG:
        return

    # Register debug endpoints
    api.router.add_route("/_debug/data", DebugDataView, methods=["GET"], name="debug-data")
    api.router.add_route(
        "/_debug/history", DebugHistoryView, methods=["GET"], name="debug-history"
    )
    api.router.add_route(
        "/_debug/select", DebugSelectView, methods=["POST"], name="debug-select"
    )
    api.router.add_route(
        "/_debug/explain", DebugExplainView, methods=["POST"], name="debug-explain"
    )
