"""
API configuration for Articles app.
"""

from django_api_kit import DjangoAPI

from .views import ArticleViewSet, AuthorViewSet, CommentViewSet, TagViewSet

# Create the API instance
api = DjangoAPI(
    title="Articles API",
    version="1.0.0",
    description="Example API demonstrating N+1 query issues with nested relationships",
)

# Register all ViewSets with full paths (no prefix stripping)
api.router.register_viewset("/api/authors", AuthorViewSet, basename="author")
api.router.register_viewset("/api/tags", TagViewSet, basename="tag")
api.router.register_viewset("/api/articles", ArticleViewSet, basename="article")
api.router.register_viewset("/api/comments", CommentViewSet, basename="comment")
