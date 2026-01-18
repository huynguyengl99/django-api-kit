"""
Article ViewSets using django_api_kit's path/query params and resolver system.

This demonstrates the new typed parameter parsing and resolver pattern:
- PathParams: Typed path parameters (e.g., article_id from URL)
- QueryParams: Typed query parameters (e.g., ?include_comments=true)
- Resolvers: Load domain objects and store in request.ctx

Mental model:
    HTTP request
    ↓
    Parse path/query → typed objects
    ↓
    Resolvers (load domain objects)
    ↓
    Permissions (check resolved state)
    ↓
    View logic
    ↓
    Serializer (output only)
"""

from django_api_kit import PathParams, QueryParams, Resolver
from django_api_kit.exceptions import NotFound
from django_api_kit.permissions import AllowAny
from django_api_kit.request import Request
from django_api_kit.responses import Response
from django_api_kit.views import ViewSet

from .models import Article
from .schemas import ArticleOutput, AuthorOutput, CommentOutput, TagOutput


# 1️⃣ Define typed path parameters
class ArticlePath(PathParams):
    """Path parameters for article endpoints."""

    article_id: int


# 2️⃣ Define typed query parameters
class ArticleQuery(QueryParams):
    """Query parameters for article endpoints."""

    include_comments: bool = False
    include_tags: bool = False
    include_author: bool = True


# 3️⃣ Define resolver to load article
class ArticleResolver(Resolver[Article]):
    """Resolver that loads an Article and stores it in request.ctx."""

    async def resolve(
        self,
        *,
        request: Request,
        path: PathParams,
        query: QueryParams,
    ) -> Article:
        """
        Load the Article object from the database.

        Args:
            request: Current request (for storing in ctx)
            path: Typed path parameters (ArticlePath)
            query: Typed query parameters (ArticleQuery)

        Returns:
            The loaded Article instance

        Raises:
            NotFound: If article doesn't exist
        """
        # Type assertion for better IDE support (optional)
        assert isinstance(path, ArticlePath)
        assert isinstance(query, ArticleQuery)

        # Start with base queryset
        queryset = Article.objects.all()

        # Conditionally add select_related/prefetch_related based on query params
        if query.include_author:
            queryset = queryset.select_related("author")

        if query.include_tags:
            queryset = queryset.prefetch_related("tags")

        if query.include_comments:
            queryset = queryset.prefetch_related("comments")

        # Load the article
        try:
            article = await queryset.aget(pk=path.article_id)
        except Article.DoesNotExist:
            raise NotFound(f"Article {path.article_id} not found")

        # Store in request.ctx for reuse
        request.ctx.article = article

        return article


# 4️⃣ Use in ViewSet
class ArticleDetailViewSet(ViewSet):
    """
    ViewSet demonstrating path/query params and resolvers.

    URL pattern: /articles/{article_id}/
    Query params: ?include_comments=true&include_tags=true&include_author=true

    Example URLs:
    - GET /articles/123/
    - GET /articles/123/?include_comments=true
    - GET /articles/123/?include_comments=true&include_tags=true&include_author=false
    """

    # Define param classes
    path_params = ArticlePath
    query_params = ArticleQuery

    # Define resolvers (executed in order)
    resolvers = [
        ArticleResolver,
    ]

    # Permissions
    permission_classes = [AllowAny]

    async def get(self, request: Request) -> Response:
        """
        Retrieve an article.

        The article is already loaded by ArticleResolver and stored in request.ctx.
        Path and query params are already parsed and stored in request.ctx.path/query.

        No double queries. No magic. Clean.
        """
        # Access parsed params
        path: ArticlePath = request.ctx.path
        query: ArticleQuery = request.ctx.query

        # Access resolved article (already loaded by resolver)
        article: Article = request.ctx.article

        # Build output based on query params
        output = self._build_article_output(article, query)

        return Response(data=output)

    def _build_article_output(
        self, article: Article, query: ArticleQuery
    ) -> ArticleOutput:
        """
        Convert Article model to output schema.

        This runs in a sync context, so we can safely access related fields
        that were prefetched by the resolver.
        """
        # Author (conditionally loaded)
        author_output = None
        if query.include_author and article.author:
            author = article.author
            author_output = AuthorOutput(
                id=author.id,
                name=author.name,
                email=author.email,
                bio=author.bio,
            )

        # Tags (conditionally loaded)
        tags_output = []
        if query.include_tags:
            tags_output = [
                TagOutput(id=tag.id, name=tag.name, slug=tag.slug)
                for tag in article.tags.all()
            ]

        # Comments (conditionally loaded)
        comments_output = []
        if query.include_comments:
            comments_output = [
                CommentOutput(
                    id=comment.id,
                    author_name=comment.author_name,
                    content=comment.content,
                    created_at=comment.created_at,
                )
                for comment in article.comments.all()
            ]

        return ArticleOutput(
            id=article.id,
            title=article.title,
            content=article.content,
            published=article.published,
            created_at=article.created_at,
            updated_at=article.updated_at,
            author=author_output,
            tags=tags_output,
            comments=comments_output,
        )


# 5️⃣ Advanced example: Multiple resolvers
class ArticleAuthorPath(PathParams):
    """Path parameters for article author endpoint."""

    article_id: int


class ArticleAuthorQuery(QueryParams):
    """Query parameters for article author endpoint."""

    include_bio: bool = True


class ArticleAuthorResolver(Resolver[Article]):
    """Resolver that loads article for author endpoint."""

    async def resolve(
        self,
        *,
        request: Request,
        path: PathParams,
        query: QueryParams,
    ) -> Article:
        """Load article with author prefetched."""
        assert isinstance(path, ArticleAuthorPath)

        try:
            article = await Article.objects.select_related("author").aget(
                pk=path.article_id
            )
        except Article.DoesNotExist:
            raise NotFound(f"Article {path.article_id} not found")

        request.ctx.article = article
        return article


class ArticleAuthorViewSet(ViewSet):
    """
    ViewSet for article's author.

    URL pattern: /articles/{article_id}/author/
    Query params: ?include_bio=true

    This demonstrates:
    - Using the same resolver pattern for nested resources
    - Accessing related objects from resolved article
    """

    path_params = ArticleAuthorPath
    query_params = ArticleAuthorQuery
    resolvers = [ArticleAuthorResolver]
    permission_classes = [AllowAny]

    async def get(self, request: Request) -> Response:
        """Get the article's author."""
        query: ArticleAuthorQuery = request.ctx.query
        article: Article = request.ctx.article

        if not article.author:
            raise NotFound("Article has no author")

        # Author already loaded via select_related in resolver
        author = article.author

        # Build output based on query params
        output = AuthorOutput(
            id=author.id,
            name=author.name,
            email=author.email,
            bio=author.bio if query.include_bio else None,
        )

        return Response(data=output)
