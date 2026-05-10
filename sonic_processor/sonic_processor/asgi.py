"""
ASGI config for sonic_processor project.
"""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sonic_processor.settings')
application = get_asgi_application()
