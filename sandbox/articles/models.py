"""
Article models for the example app.

Includes nested relationships to test N+1 query issues:
- Author (ForeignKey) - one author per article
- Comment (ForeignKey) - many comments per article
- Tag (ManyToMany) - many tags per article
"""

from django.db import models


class Author(models.Model):
    """Author model - linked to articles via ForeignKey."""

    name = models.CharField(max_length=100)
    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "articles"

    def __str__(self) -> str:
        return self.name


class Tag(models.Model):
    """Tag model - linked to articles via ManyToMany."""

    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        app_label = "articles"

    def __str__(self) -> str:
        return self.name


class Article(models.Model):
    """Article model with nested relationships."""

    title = models.CharField(max_length=200)
    content = models.TextField()
    published = models.BooleanField(default=False)

    # ForeignKey to Author - will cause N+1 if not using select_related
    author = models.ForeignKey(
        Author,
        on_delete=models.CASCADE,
        related_name="articles",
        null=True,  # Allow null for existing data
        blank=True,
    )

    # ManyToMany to Tag - will cause N+1 if not using prefetch_related
    tags = models.ManyToManyField(Tag, related_name="articles", blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "articles"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class Comment(models.Model):
    """Comment model - linked to articles via ForeignKey."""

    article = models.ForeignKey(
        Article,
        on_delete=models.CASCADE,
        related_name="comments",
    )
    author_name = models.CharField(max_length=100)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "articles"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Comment by {self.author_name} on {self.article.title}"
