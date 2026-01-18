"""
Debug data store for django_api_kit framework.

Stores debug information for recent requests, similar to Django Debug Toolbar.
"""

import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any


@dataclass
class QueryInfo:
    """Information about a single SQL query."""

    sql: str  # Formatted SQL with actual param values (for display)
    raw_sql: str  # Original SQL with placeholders (for similar detection)
    time: float  # in seconds
    start_offset: float = 0.0  # seconds from request start (for timeline)
    params: Any = None
    # Stack trace as list of tuples: (filename, line_no, func_name, source_line)
    stacktrace: list[tuple[str, int, str, str]] | None = None

    # Populated during analysis
    is_duplicate: bool = False
    is_similar: bool = False
    duplicate_count: int = 0
    similar_count: int = 0
    duplicate_color: str | None = None
    similar_color: str | None = None


@dataclass
class DebugData:
    """Debug data for a single request."""

    id: str
    method: str
    path: str
    status_code: int
    duration: float  # in seconds
    queries: list[QueryInfo] = field(default_factory=list)

    # Computed stats
    total_sql_time: float = 0.0
    query_count: int = 0
    duplicate_count: int = 0
    similar_count: int = 0

    def analyze(self) -> None:
        """Analyze queries for duplicates and similar queries."""
        self.query_count = len(self.queries)
        self.total_sql_time = sum(q.time for q in self.queries)

        # Group queries for duplicate/similar detection
        similar_groups: dict[str, list[QueryInfo]] = {}
        duplicate_groups: dict[str, list[QueryInfo]] = {}

        for query in self.queries:
            # Similar: same SQL structure (using raw_sql with placeholders)
            similar_key = query.raw_sql
            if similar_key not in similar_groups:
                similar_groups[similar_key] = []
            similar_groups[similar_key].append(query)

            # Duplicate: same SQL with same param values (exact match)
            dup_key = query.sql  # sql already has params interpolated
            if dup_key not in duplicate_groups:
                duplicate_groups[dup_key] = []
            duplicate_groups[dup_key].append(query)

        # Mark duplicates and similar queries
        colors = _color_generator()

        for group in similar_groups.values():
            if len(group) > 1:
                color = next(colors)
                self.similar_count += len(group)
                for query in group:
                    query.is_similar = True
                    query.similar_count = len(group)
                    query.similar_color = color

        for group in duplicate_groups.values():
            if len(group) > 1:
                color = next(colors)
                self.duplicate_count += len(group)
                for query in group:
                    query.is_duplicate = True
                    query.duplicate_count = len(group)
                    query.duplicate_color = color

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "id": self.id,
            "method": self.method,
            "path": self.path,
            "status_code": self.status_code,
            "duration_ms": round(self.duration * 1000, 2),
            "query_count": self.query_count,
            "total_sql_time_ms": round(self.total_sql_time * 1000, 2),
            "duplicate_count": self.duplicate_count,
            "similar_count": self.similar_count,
            "queries": [
                {
                    "sql": q.sql,
                    "time_ms": round(q.time * 1000, 2),
                    "start_offset_ms": round(q.start_offset * 1000, 2),
                    "is_duplicate": q.is_duplicate,
                    "is_similar": q.is_similar,
                    "duplicate_count": q.duplicate_count,
                    "similar_count": q.similar_count,
                    "duplicate_color": q.duplicate_color,
                    "similar_color": q.similar_color,
                    "stacktrace": [
                        {
                            "filename": frame[0],
                            "lineno": frame[1],
                            "function": frame[2],
                            "code": frame[3],
                        }
                        for frame in (q.stacktrace or [])
                    ],
                }
                for q in self.queries
            ],
        }


def _color_generator():
    """Generate contrasting colors for highlighting."""
    colors = [
        "#e74c3c",  # red
        "#3498db",  # blue
        "#2ecc71",  # green
        "#f39c12",  # orange
        "#9b59b6",  # purple
        "#1abc9c",  # teal
        "#e91e63",  # pink
        "#00bcd4",  # cyan
        "#ff5722",  # deep orange
        "#8bc34a",  # light green
    ]
    i = 0
    while True:
        yield colors[i % len(colors)]
        i += 1


class DebugStore:
    """
    Store for debug data from recent requests.

    Thread-safe storage for debug information that can be retrieved
    by the debug panel.
    """

    def __init__(self, max_size: int = 25):
        self.max_size = max_size
        self._store: OrderedDict[str, DebugData] = OrderedDict()

    def create(self, method: str, path: str) -> DebugData:
        """Create a new debug data entry for a request."""
        debug_id = uuid.uuid4().hex
        data = DebugData(
            id=debug_id,
            method=method,
            path=path,
            status_code=0,
            duration=0.0,
        )
        return data

    def store(self, data: DebugData) -> None:
        """Store debug data and trim old entries."""
        data.analyze()
        self._store[data.id] = data

        # Remove oldest entries if over limit
        while len(self._store) > self.max_size:
            self._store.popitem(last=False)

    def get(self, debug_id: str) -> DebugData | None:
        """Retrieve debug data by ID."""
        return self._store.get(debug_id)

    def get_latest(self) -> DebugData | None:
        """Get the most recent debug data."""
        if self._store:
            return next(reversed(self._store.values()))
        return None

    def get_history(self, limit: int = 10) -> list[dict[str, Any]]:
        """Get summary of recent requests."""
        items = list(reversed(self._store.values()))[:limit]
        return [
            {
                "id": d.id,
                "method": d.method,
                "path": d.path,
                "status_code": d.status_code,
                "duration_ms": round(d.duration * 1000, 2),
                "query_count": d.query_count,
            }
            for d in items
        ]

    def clear(self) -> None:
        """Clear all stored debug data."""
        self._store.clear()


# Global debug store instance
debug_store = DebugStore()
