from pathlib import Path

from .base import *  # noqa: F403

DEBUG = False

STATIC_ROOT = BASE_DIR / "staticfiles"  # noqa: F405

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path("/app/data/db.sqlite3"),
    }
}
