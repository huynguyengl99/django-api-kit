"""
Resolver system for loading domain objects into request context.

Resolvers:
- Load domain objects from path/query params
- Execute in deterministic order (no DI graph)
- Store results in request.ctx for reuse
- Are fully typed and explicit
"""

from typing import Generic, TypeVar, TYPE_CHECKING

from .params import PathParams, QueryParams

if TYPE_CHECKING:
    from .request import Request


__all__ = ["Resolver"]


T = TypeVar("T")


class Resolver(Generic[T]):
    """
    Base class for resolvers that load domain objects.

    Resolvers do ONE thing:
    - Load a domain object (from DB, cache, etc.)
    - Store it in request.ctx for reuse
    - Return it for immediate use if needed

    Example:
        class ArticleResolver(Resolver[Article]):
            async def resolve(
                self,
                *,
                request,
                path: PathParams,
                query: QueryParams,
            ) -> Article:
                article = await Article.objects.aget(
                    pk=path.article_id
                )
                request.ctx.article = article
                return article

    Rules:
    - Resolvers do NOT do permissions (permissions consume resolved objects)
    - Resolvers do NOT do validation (params are already validated)
    - Resolvers execute in list order (deterministic, not graph-based)
    - Later resolvers can use objects from earlier resolvers via request.ctx
    """

    async def resolve(
        self,
        *,
        request: "Request",
        path: PathParams,
        query: QueryParams,
    ) -> T:
        """
        Load and return a domain object.

        Args:
            request: Current request (for storing in ctx)
            path: Typed path parameters
            query: Typed query parameters

        Returns:
            The loaded domain object

        Raises:
            NotFound: If object doesn't exist
            PermissionDenied: If user can't access (though permissions should handle this)
        """
        raise NotImplementedError(
            f"{self.__class__.__name__} must implement resolve()"
        )


async def execute_resolvers(
    resolvers: list[type[Resolver]],
    *,
    request: "Request",
    path: PathParams,
    query: QueryParams,
) -> None:
    """
    Execute resolvers in deterministic order.

    This is NOT a DI graph. Execution order is exactly the list order.

    Args:
        resolvers: List of resolver classes to execute
        request: Current request
        path: Typed path parameters
        query: Typed query parameters

    Example:
        resolvers = [
            ArticleResolver,
            ArticleMemberResolver,
        ]

        await execute_resolvers(
            resolvers,
            request=request,
            path=request.ctx.path,
            query=request.ctx.query,
        )

        # Now request.ctx.article and request.ctx.article_member are available
    """
    for resolver_cls in resolvers:
        resolver = resolver_cls()
        await resolver.resolve(
            request=request,
            path=path,
            query=query,
        )
