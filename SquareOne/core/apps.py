"""
App Configuration
Configures the 'core' application, including unique naming and signal registration on startup.
"""
from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "core"

    def ready(self):
        import core.signals
