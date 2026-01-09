"""Management command to generate encryption key."""
import secrets
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = 'Generate a new encryption key for credentials storage'

    def handle(self, *args, **options):
        """Generate and display a new encryption key."""
        key = secrets.token_urlsafe(32)
        self.stdout.write(self.style.SUCCESS('Generated encryption key:'))
        self.stdout.write(self.style.WARNING(key))
        self.stdout.write('')
        self.stdout.write('Add this to your .env file:')
        self.stdout.write(f'ENCRYPTION_KEY={key}')
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('IMPORTANT: Keep this key safe and never commit to version control!'))
