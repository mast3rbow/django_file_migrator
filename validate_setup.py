"""
Validation script to verify the Django File Migrator configuration.
Run this with: python manage.py shell < validate_setup.py
"""

from django.conf import settings
from migration.models import Customer, DropboxConnection, SharePointConnection, DropboxFile, MigrationTask
from django.contrib.auth.models import User

print("=" * 60)
print("DJANGO FILE MIGRATOR - SETUP VALIDATION")
print("=" * 60)

# Check environment variables
print("\n1. ENVIRONMENT VARIABLES")
print("-" * 60)
encryption_key = getattr(settings, 'ENCRYPTION_KEY', None)
if encryption_key:
    print("✓ ENCRYPTION_KEY configured")
else:
    print("✗ ENCRYPTION_KEY not found - generate with: python manage.py generate_encryption_key")

# Check database models
print("\n2. DATABASE MODELS")
print("-" * 60)
models = [Customer, DropboxConnection, SharePointConnection, DropboxFile, MigrationTask]
for model in models:
    try:
        count = model.objects.count()
        print(f"✓ {model.__name__}: {count} records")
    except Exception as e:
        print(f"✗ {model.__name__}: {str(e)}")

# Check migrations
print("\n3. MIGRATIONS")
print("-" * 60)
from django.db.migrations.executor import MigrationExecutor
from django.db import connection
executor = MigrationExecutor(connection)
plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
if not plan:
    print("✓ All migrations applied")
else:
    print(f"✗ {len(plan)} pending migrations - run: python manage.py migrate")

# Check Django Q configuration
print("\n4. DJANGO-Q2 CONFIGURATION")
print("-" * 60)
try:
    q_conf = settings.Q_CLUSTER
    print(f"✓ Q_CLUSTER configured")
    print(f"  - Workers: {q_conf.get('workers', 4)}")
    print(f"  - Timeout: {q_conf.get('timeout', 300)}s")
    print(f"  - Bulk size: {q_conf.get('bulk_size', 5)}")
except Exception as e:
    print(f"✗ Q_CLUSTER error: {str(e)}")

# Check middleware
print("\n5. MIDDLEWARE & SESSIONS")
print("-" * 60)
session_middleware = 'django.contrib.sessions.middleware.SessionMiddleware'
if session_middleware in settings.MIDDLEWARE:
    print("✓ SessionMiddleware enabled")
else:
    print("✗ SessionMiddleware not in MIDDLEWARE - add it to settings.py")

# Check required apps
print("\n6. INSTALLED APPS")
print("-" * 60)
required_apps = ['django_q', 'migration']
for app in required_apps:
    if app in settings.INSTALLED_APPS:
        print(f"✓ {app} installed")
    else:
        print(f"✗ {app} not in INSTALLED_APPS")

# Check templates exist
print("\n7. TEMPLATES")
print("-" * 60)
import os
template_dir = os.path.join(settings.BASE_DIR, 'migration', 'templates', 'migration')
if os.path.exists(template_dir):
    templates = [f for f in os.listdir(template_dir) if f.endswith('.html')]
    print(f"✓ Found {len(templates)} templates in {template_dir}")
    required_templates = [
        'dashboard.html',
        'customer_list.html',
        'create_tasks.html',
        'connect_dropbox.html',
        'connect_sharepoint_step1.html',
        'connect_sharepoint_step2.html',
        'connect_sharepoint_step3.html',
    ]
    for tmpl in required_templates:
        if tmpl in templates:
            print(f"  ✓ {tmpl}")
        else:
            print(f"  ✗ {tmpl} missing")
else:
    print(f"✗ Template directory not found: {template_dir}")

# Check URL configuration
print("\n8. URL CONFIGURATION")
print("-" * 60)
from django.urls import reverse
url_names = [
    'migration:customers',
    'migration:dashboard',
    'migration:connect_dropbox',
    'migration:connect_sharepoint_step1',
    'migration:connect_sharepoint_step2',
    'migration:connect_sharepoint_step3',
    'migration:start_index',
    'migration:create_migration_tasks',
    'migration:start_migration',
    'migration:retry_failed',
]
for url_name in url_names:
    try:
        reverse(url_name, kwargs={'customer_slug': 'test-slug'} if 'customer_slug' in url_name else {})
        print(f"✓ {url_name}")
    except Exception as e:
        print(f"✗ {url_name}: {str(e)}")

# Check services
print("\n9. SERVICES")
print("-" * 60)
try:
    from migration.services.dropbox_service import DropboxService
    print("✓ DropboxService importable")
except Exception as e:
    print(f"✗ DropboxService error: {str(e)}")

try:
    from migration.services.sharepoint_service import SharePointService
    print("✓ SharePointService importable")
except Exception as e:
    print(f"✗ SharePointService error: {str(e)}")

try:
    from migration.services.verification_service import VerificationService
    print("✓ VerificationService importable")
except Exception as e:
    print(f"✗ VerificationService error: {str(e)}")

try:
    from migration.utils.sharepoint_utils import SharePointConnectionHelper
    print("✓ SharePointConnectionHelper importable")
except Exception as e:
    print(f"✗ SharePointConnectionHelper error: {str(e)}")

# Check tasks
print("\n10. BACKGROUND TASKS")
print("-" * 60)
try:
    from migration.tasks import index_dropbox_files, migrate_file, verify_file, retry_failed_tasks
    print("✓ All background tasks importable")
except Exception as e:
    print(f"✗ Background tasks error: {str(e)}")

print("\n" + "=" * 60)
print("VALIDATION COMPLETE")
print("=" * 60)
print("\nNext steps:")
print("1. Ensure ENCRYPTION_KEY is set in environment")
print("2. Run: python manage.py migrate")
print("3. Run: python manage.py qcluster (in separate terminal)")
print("4. Navigate to http://localhost:8000/migration/customers/")
