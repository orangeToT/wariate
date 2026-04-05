# ruff: noqa: F403, F405
from .base import *

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

# DRF packages not yet installed -- exclude until `uv sync` is run
_drf_apps = {"rest_framework", "corsheaders"}
INSTALLED_APPS = [app for app in INSTALLED_APPS if app not in _drf_apps]
MIDDLEWARE = [m for m in MIDDLEWARE if m != "corsheaders.middleware.CorsMiddleware"]
