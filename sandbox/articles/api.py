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

# Register all ViewSets
api.router.register_viewset("/authors", AuthorViewSet, basename="author")
api.router.register_viewset("/tags", TagViewSet, basename="tag")
api.router.register_viewset("/articles", ArticleViewSet, basename="article")
api.router.register_viewset("/comments", CommentViewSet, basename="comment")
