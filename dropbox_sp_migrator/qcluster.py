"""Django-Q2 cluster configuration."""
import logging
import django

# Setup Django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'dropbox_sp_migrator.settings')
django.setup()

from django.conf import settings

# Configure logging for the cluster
logger = logging.getLogger(__name__)

# Import Q configuration
try:
    from django_q.cluster import start
    from django_q.conf import Conf
    
    # The configuration is read from settings.Q_CLUSTER
    # This file is optional and mainly for advanced configurations
    logger.info("Django-Q2 cluster configuration loaded")
except ImportError:
    logger.error("django-q2 not installed")

if __name__ == '__main__':
    start()
