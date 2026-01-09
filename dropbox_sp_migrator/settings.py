"""Django settings for dropbox_sp_migrator project."""
import os
from pathlib import Path

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-dev-key-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'True').lower() == 'true'

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_q',
    'migration',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'dropbox_sp_migrator.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'migration', 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'dropbox_sp_migrator.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db_data', 'db.sqlite3'),
        'CONN_MAX_AGE': 0,  # Disable persistent connections
        'OPTIONS': {
            'timeout': 30,  # Wait up to 30s for lock (SQLite concurrency)
            'check_same_thread': False,
        }
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Login URL
LOGIN_URL = 'admin:login'

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'migration.log'),
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console', 'file'],
        'level': 'INFO',
    },
    'loggers': {
        'migration': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django_q': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Django-Q2 Configuration
# Using database worker for lightweight setup (SQLite + DB ORM)
Q_CLUSTER = {
    'name': 'migration',
    'workers': int(os.environ.get('Q_WORKERS', 2)),  # Reduced for low-resource
    'timeout': int(os.environ.get('Q_TIMEOUT', 3600)),  # Increased from 600s to 1 hour for streaming
    'retry': int(os.environ.get('Q_RETRY', 120)),
    'queue_limit': int(os.environ.get('Q_QUEUE_LIMIT', 100)),
    'bulk': int(os.environ.get('Q_BULK', 5)),
    'orm': 'default',  # Use Django ORM (database) for task storage
    'catch_up': False,
    'max_attempts': 0,  # Unlimited attempts by default
    # Low-resource settings
    'poll': int(os.environ.get('Q_POLL', 5000)),  # Poll every 5 seconds (default 300ms)
}

# Encryption key for storing credentials
# CRITICAL: Must be generated and stored in environment variable
# Generate with: python -c "import secrets; print(secrets.token_urlsafe(32))"
ENCRYPTION_KEY = os.environ.get('ENCRYPTION_KEY')
if not ENCRYPTION_KEY:
    if DEBUG:
        # Use a default for development only
        ENCRYPTION_KEY = '00000000000000000000000000000000'
    else:
        raise ValueError("ENCRYPTION_KEY environment variable must be set in production")

# OAuth/API Configuration
# These should be stored in environment variables
DROPBOX_CLIENT_ID = os.environ.get('DROPBOX_CLIENT_ID')
DROPBOX_CLIENT_SECRET = os.environ.get('DROPBOX_CLIENT_SECRET')
DROPBOX_REDIRECT_URI = os.environ.get('DROPBOX_REDIRECT_URI', 'http://localhost:8000/auth/dropbox/callback')

# SharePoint OAuth is handled per-customer, but these are for initial setup
SHAREPOINT_TENANT_ID = os.environ.get('SHAREPOINT_TENANT_ID')
SHAREPOINT_SITE_ID = os.environ.get('SHAREPOINT_SITE_ID')
