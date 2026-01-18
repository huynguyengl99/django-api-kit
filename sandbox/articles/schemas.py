"""
msgspec schemas for Article API.

These are used for fast JSON serialization/deserialization.
Includes nested schemas to demonstrate N+1 query issues.

Uses the recommended `from_model` pattern for converting Django models
to msgspec Structs - this keeps conversion logic with the schema itself,
making it reusable and composable.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

import msgspec

if TYPE_CHECKING:
    from .models import Article, Author, Comment, Tag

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

    @classmethod
    def from_model(cls, author: Author) -> AuthorOutput:
        """Convert Author model to output schema."""
        return cls(
            id=author.id,
            name=author.name,
            email=author.email,
            bio=author.bio,
        )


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

    @classmethod
    def from_model(cls, tag: Tag) -> TagOutput:
        """Convert Tag model to output schema."""
        return cls(
            id=tag.id,
            name=tag.name,
            slug=tag.slug,
        )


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

    @classmethod
    def from_model(cls, comment: Comment) -> CommentOutput:
        """Convert Comment model to output schema."""
        return cls(
            id=comment.id,
            author_name=comment.author_name,
            content=comment.content,
            created_at=comment.created_at,
        )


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

    @classmethod
    def from_model(cls, article: Article) -> ArticleOutput:
        """
        Convert Article model to output schema.

        Composes nested schemas using their from_model methods.
        Requires prefetch_related/select_related on queryset for efficiency.
        """
        return cls(
            id=article.id,
            title=article.title,
            content=article.content,
            published=article.published,
            created_at=article.created_at,
            updated_at=article.updated_at,
            author=AuthorOutput.from_model(article.author) if article.author else None,
            tags=[TagOutput.from_model(tag) for tag in article.tags.all()],
            comments=[CommentOutput.from_model(c) for c in article.comments.all()],
        )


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

    @classmethod
    def from_model(
        cls,
        article: Article,
        *,
        include_author: bool = True,
        include_tags: bool = True,
    ) -> ArticleListOutput:
        """
        Convert Article model to list output schema.

        Context-aware serialization: pass flags to control what's included.
        This avoids computing/fetching data that won't be used.

        Args:
            article: The Article model instance
            include_author: Whether to include author data
            include_tags: Whether to include tags data
        """
        return cls(
            id=article.id,
            title=article.title,
            published=article.published,
            created_at=article.created_at,
            author=(
                AuthorOutput.from_model(article.author)
                if include_author and article.author
                else None
            ),
            tags=(
                [TagOutput.from_model(tag) for tag in article.tags.all()]
                if include_tags
                else []
            ),
            comment_count=article.comments.count(),
        )
