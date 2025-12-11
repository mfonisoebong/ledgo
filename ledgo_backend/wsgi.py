"""
WSGI config for ledgo_backend project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application
from dotenv import load_dotenv

load_dotenv()

DEBUG = os.getenv("DEBUG")

if DEBUG == "True":
    os.environ.setdefault(
        "DJANGO_SETTINGS_MODULE", "ledgo_backend.settings.development"
    )
else:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ledgo_backend.settings.production")

application = get_wsgi_application()
