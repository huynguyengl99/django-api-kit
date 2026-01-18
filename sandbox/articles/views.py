"""
Article ViewSets using django_api_kit framework.

NOTE: Intentionally NOT using select_related/prefetch_related
to demonstrate N+1 query issues in the debug panel!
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
    """ViewSet for Author model."""

    queryset = Author.objects.all()
    permission_classes = [AllowAny]
    output = AuthorOutput
    input = AuthorInput

    def _to_output(self, obj: Author) -> AuthorOutput:
        return AuthorOutput(
            id=obj.id,
            name=obj.name,
            email=obj.email,
            bio=obj.bio,
        )


class TagViewSet(ModelViewSet[Tag, TagOutput]):
    """ViewSet for Tag model."""

    queryset = Tag.objects.all()
    permission_classes = [AllowAny]
    output = TagOutput
    input = TagInput

    def _to_output(self, obj: Tag) -> TagOutput:
        return TagOutput(
            id=obj.id,
            name=obj.name,
            slug=obj.slug,
        )


class CommentViewSet(ModelViewSet[Comment, CommentOutput]):
    """ViewSet for Comment model."""

    queryset = Comment.objects.all()
    permission_classes = [AllowAny]
    output = CommentOutput
    input = CommentInput

    def _to_output(self, obj: Comment) -> CommentOutput:
        return CommentOutput(
            id=obj.id,
            author_name=obj.author_name,
            content=obj.content,
            created_at=obj.created_at,
        )


class ArticleViewSet(ModelViewSet[Article, ArticleOutput]):
    """
    ViewSet for Article model with nested relationships.

    Uses select_related and prefetch_related to avoid N+1 queries:
    - select_related('author') - JOINs author in main query
    - prefetch_related('tags') - 1 extra query for all tags
    - prefetch_related('comments') - 1 extra query for all comments

    Result: 4 queries total instead of 1 + N*3 queries!

    Provides CRUD operations:
    - GET /articles/ - List all articles
    - POST /articles/ - Create a new article
    - GET /articles/{id}/ - Retrieve an article
    - PUT /articles/{id}/ - Update an article
    - PATCH /articles/{id}/ - Partial update an article
    - DELETE /articles/{id}/ - Delete an article
    """

    # Optimized queryset with prefetching to avoid N+1
    # queryset = Article.objects.all()
    queryset = (
        Article.objects
        .select_related("author")      # ForeignKey - JOIN in main query
        .prefetch_related("tags")      # ManyToMany - 1 extra query
        .prefetch_related("comments")  # Reverse FK - 1 extra query
    )
    permission_classes = [AllowAny]

    # Schema classes for serialization
    output = ArticleOutput
    input = ArticleInput

    def _to_output(self, obj: Article) -> ArticleOutput:
        """
        Convert Article model to output schema.

        This runs in a sync context (wrapped by framework's sync_to_async),
        so we can safely access related fields.

        With select_related/prefetch_related on the queryset, these accesses
        use cached data - no additional queries!
        """
        # Already loaded via select_related('author')
        author = obj.author
        author_output = (
            AuthorOutput(
                id=author.id,
                name=author.name,
                email=author.email,
                bio=author.bio,
            )
            if author
            else None
        )

        # Already loaded via prefetch_related('tags')
        tags_output = [
            TagOutput(id=tag.id, name=tag.name, slug=tag.slug)
            for tag in obj.tags.all()
        ]

        # Already loaded via prefetch_related('comments')
        comments_output = [
            CommentOutput(
                id=comment.id,
                author_name=comment.author_name,
                content=comment.content,
                created_at=comment.created_at,
            )
            for comment in obj.comments.all()
        ]

        return ArticleOutput(
            id=obj.id,
            title=obj.title,
            content=obj.content,
            published=obj.published,
            created_at=obj.created_at,
            updated_at=obj.updated_at,
            author=author_output,
            tags=tags_output,
            comments=comments_output,
        )
