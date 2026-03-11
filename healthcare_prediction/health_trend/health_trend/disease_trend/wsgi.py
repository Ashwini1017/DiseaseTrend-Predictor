"""
WSGI config for disease_trend project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')

application = get_wsgi_application()
