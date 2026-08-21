# Accounts app config
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'
    verbose_name = 'User Accounts'

    def ready(self):
        # Connect signals (UserProfile auto-creation) on app init.
        from . import signals  # noqa: F401
