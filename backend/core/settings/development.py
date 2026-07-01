"""
Development settings — imports everything from base and applies dev-only overrides.
"""

from .base import *  # noqa: F401, F403

# ─── Security ────────────────────────────────────────────────────────────────
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']


# ─── DRF — enable BrowsableAPI in development only ───────────────────────────
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = (          # noqa: F405
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',    # dev only
)


# ─── Logging ─────────────────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {module} — {message}',
            'style': '{',
        },
        'simple': {
            'format': '[{levelname}] {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.db.backends': {
            'handlers': ['console'],
            'level': 'DEBUG',   # Log SQL queries in dev
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Swagger UI and documentation settings for development
# Only active because Spectacular views will be gated by request checks or DEBUG.
# drf-spectacular supports this by default.


# Use Local Memory Cache in development to avoid requiring a running Redis instance
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'sublm-local-memcache',
    }
}


