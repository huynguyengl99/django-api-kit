"""
Article ViewSets using django_api_kit framework.

Demonstrates the recommended `from_model` pattern where conversion logic
lives on the schema itself. ViewSets become simple and declarative.

NOTE: Uses select_related/prefetch_related to avoid N+1 query issues.
"""

from django_api_kit.permissions import AllowAny
from django_api_kit.views import ModelViewSet

from .models import Article, Author, Comment, Tag
from .schemas import (
    ArticleInput,
    ArticleOutput,
    AuthorInput,
    AuthorOutput,
    CommentInput,
    CommentOutput,
    TagInput,
    TagOutput,
)


class AuthorViewSet(ModelViewSet[Author, AuthorOutput]):
    """
    ViewSet for Author model.

    No _to_output override needed - framework auto-detects
    AuthorOutput.from_model() and uses it.
    """

    queryset = Author.objects.all()
    permission_classes = [AllowAny]
    output = AuthorOutput
    input = AuthorInput


class TagViewSet(ModelViewSet[Tag, TagOutput]):
    """
    ViewSet for Tag model.

    No _to_output override needed - framework auto-detects
    TagOutput.from_model() and uses it.
    """

    queryset = Tag.objects.all()
    permission_classes = [AllowAny]
    output = TagOutput
    input = TagInput


class CommentViewSet(ModelViewSet[Comment, CommentOutput]):
    """
    ViewSet for Comment model.

    No _to_output override needed - framework auto-detects
    CommentOutput.from_model() and uses it.
    """

    queryset = Comment.objects.all()
    permission_classes = [AllowAny]
    output = CommentOutput
    input = CommentInput


class ArticleViewSet(ModelViewSet[Article, ArticleOutput]):
    """
    ViewSet for Article model with nested relationships.

    Uses select_related and prefetch_related to avoid N+1 queries:
    - select_related('author') - JOINs author in main query
    - prefetch_related('tags') - 1 extra query for all tags
    - prefetch_related('comments') - 1 extra query for all comments

    Result: 4 queries total instead of 1 + N*3 queries!

    The ArticleOutput.from_model() handles nested serialization by
    composing AuthorOutput.from_model(), TagOutput.from_model(), etc.

    Provides CRUD operations:
    - GET /articles/ - List all articles
    - POST /articles/ - Create a new article
    - GET /articles/{id}/ - Retrieve an article
    - PUT /articles/{id}/ - Update an article
    - PATCH /articles/{id}/ - Partial update an article
    - DELETE /articles/{id}/ - Delete an article
    """

    # Optimized queryset with prefetching to avoid N+1
    queryset = (
        Article.objects.select_related("author")  # ForeignKey - JOIN in main query
        .prefetch_related("tags")  # ManyToMany - 1 extra query
        .prefetch_related("comments")  # Reverse FK - 1 extra query
    )
    permission_classes = [AllowAny]

    # Schema classes - ArticleOutput.from_model() is auto-detected
    output = ArticleOutput
    input = ArticleInput


# ============== Context-Aware Serialization Example ==============
#
# When you need to pass context to from_model(), override _to_output:
#
#   from .schemas import ArticleListOutput
#
#   class ArticleListViewSet(ModelViewSet[Article, ArticleListOutput]):
#       output = ArticleListOutput
#       queryset = Article.objects.select_related("author").prefetch_related("tags")
#
#       def _to_output(self, obj: Article) -> ArticleListOutput:
#           # Access request via self._request (set by list())
#           include_author = self._request.query_params.get("include_author", "true") == "true"
#           include_tags = self._request.query_params.get("include_tags", "true") == "true"
#
#           return ArticleListOutput.from_model(
#               obj,
#               include_author=include_author,
#               include_tags=include_tags,
#           )
#
# Usage:
#   GET /articles-list/?include_author=false  # Skip author data
#   GET /articles-list/?include_tags=false    # Skip tags data
