"""
msgspec schemas for Article API.

These are used for fast JSON serialization/deserialization.
Includes nested schemas to demonstrate N+1 query issues.
"""

from datetime import datetime

import msgspec

# ============== Author Schemas ==============


class AuthorInput(msgspec.Struct):
    """Input schema for creating/updating authors."""

    name: str
    email: str
    bio: str = ""


class AuthorOutput(msgspec.Struct):
    """Output schema for author responses."""

    id: int
    name: str
    email: str
    bio: str


# ============== Tag Schemas ==============


class TagInput(msgspec.Struct):
    """Input schema for creating tags."""

    name: str
    slug: str


class TagOutput(msgspec.Struct):
    """Output schema for tag responses."""

    id: int
    name: str
    slug: str


# ============== Comment Schemas ==============


class CommentInput(msgspec.Struct):
    """Input schema for creating comments."""

    author_name: str
    content: str


class CommentOutput(msgspec.Struct):
    """Output schema for comment responses."""

    id: int
    author_name: str
    content: str
    created_at: datetime


# ============== Article Schemas ==============


class ArticleInput(msgspec.Struct):
    """Input schema for creating/updating articles."""

    title: str
    content: str
    published: bool = False
    author_id: int | None = None
    tag_ids: list[int] = []


class ArticleOutput(msgspec.Struct):
    """Output schema for article responses with nested data."""

    id: int
    title: str
    content: str
    published: bool
    created_at: datetime
    updated_at: datetime
    # Nested objects - will cause N+1 queries without prefetch!
    author: AuthorOutput | None = None
    tags: list[TagOutput] = []
    comments: list[CommentOutput] = []


class ArticleListOutput(msgspec.Struct):
    """Output schema for article list with nested author and tags."""

    id: int
    title: str
    published: bool
    created_at: datetime
    # Nested objects - will cause N+1 queries without prefetch!
    author: AuthorOutput | None = None
    tags: list[TagOutput] = []
    comment_count: int = 0
