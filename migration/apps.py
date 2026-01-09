"""App configuration for the migration application."""
from django.apps import AppConfig


class MigrationConfig(AppConfig):
    """Configuration for the migration app."""
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'migration'
