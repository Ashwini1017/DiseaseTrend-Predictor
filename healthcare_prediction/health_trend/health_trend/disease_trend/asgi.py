"""
ASGI config for disease_trend project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'disease_trend.settings')

application = get_asgi_application()
