"""Django app configuration for articles example."""

from django.apps import AppConfig


class ArticlesConfig(AppConfig):
    """Configuration for articles example app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "articles"
    label = "articles"
