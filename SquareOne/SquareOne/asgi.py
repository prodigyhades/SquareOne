"""
ASGI config for SquareOne project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/asgi/
"""

"""
ASGI Config for SquareOne
Entry point for ASGI-compatible web servers, enabling asynchronous capabilities if needed.
"""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "SquareOne.settings")

application = get_asgi_application()
