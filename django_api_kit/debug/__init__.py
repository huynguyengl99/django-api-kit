"""
Debug toolbar for django_api_kit framework.

Provides SQL query tracking, duplicate detection, and debug panels
for Swagger/Scalar documentation pages.
"""

from .middleware import DebugMiddleware
from .panel import DebugPanel
from .store import DebugStore, debug_store

__all__ = [
    "DebugStore",
    "debug_store",
    "DebugMiddleware",
    "DebugPanel",
]
