# ruff: noqa: F403, F405
from .base import *

from dotenv import load_dotenv

load_dotenv()

DEBUG = os.getenv("DEBUG", True)


INSTALLED_APPS += [
    "debug_toolbar",
]

MIDDLEWARE += [
    "debug_toolbar.middleware.DebugToolbarMiddleware",
]
