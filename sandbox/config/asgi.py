"""
ASGI config for my_app project.

It exposes the ASGI callable as a module-level variable named ``application``.

https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")

# Initialize Django ASGI application early to ensure apps are loaded
django_asgi_app = get_asgi_application()

# Import after Django setup
from django_api_kit import DjangoAPIApplication

from articles.api import api

# Create the combined application
# Priority-based routing: new router tries first, Django fallback
# Both can handle /api/* routes, new router takes priority
application = DjangoAPIApplication(
    api=api,
    fallback=django_asgi_app,
    api_prefix="",  # Empty prefix = priority-based routing
)
