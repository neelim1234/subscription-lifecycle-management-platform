"""
Base settings for Subscription Lifecycle Management Platform.

Shared across all environments. Environment-specific files import from here.
"""

import os
from pathlib import Path
from decouple import config, Csv
from datetime import timedelta

# ─── Path Configuration ──────────────────────────────────────────────────────
# backend/
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# ─── Security ────────────────────────────────────────────────────────────────
SECRET_KEY = config('SECRET_KEY')

AUTH_USER_MODEL = 'users.User'


# ─── Application Definition ──────────────────────────────────────────────────
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_celery_beat',
    'drf_spectacular',
]

LOCAL_APPS = [
    'apps.users',
    'apps.businesses',
    'apps.customers',
    'apps.subscriptions',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS


# ─── Middleware ───────────────────────────────────────────────────────────────
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',          # CORS — must be before CommonMiddleware
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


# ─── URL & WSGI ──────────────────────────────────────────────────────────────
ROOT_URLCONF = 'core.urls'
WSGI_APPLICATION = 'core.wsgi.application'
ASGI_APPLICATION = 'core.asgi.application'


# ─── Templates ───────────────────────────────────────────────────────────────
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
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


# ─── Database ────────────────────────────────────────────────────────────────
# PostgreSQL — configure via .env
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': config('DB_NAME', default='subscription_db'),
        'USER': config('DB_USER', default='postgres'),
        'PASSWORD': config('DB_PASSWORD', default=''),
        'HOST': config('DB_HOST', default='localhost'),
        'PORT': config('DB_PORT', default='5432'),
        'OPTIONS': {
            'connect_timeout': 10,
        },
        # Separate PostgreSQL test database — preserves PostgreSQL-specific
        # constraint behaviour (CHECK, partial indexes, JSONB) in tests.
        'TEST': {
            'NAME': config('DB_TEST_NAME', default='subscription_db_test'),
        },
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# ─── Password Validation ─────────────────────────────────────────────────────
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]


# ─── Internationalization ─────────────────────────────────────────────────────
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'   # Local timezone for Celery Beat schedule (02:00/02:05 AM)
USE_I18N = True
USE_TZ = True


# ─── Static Files ────────────────────────────────────────────────────────────
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'


# ─── Django REST Framework ───────────────────────────────────────────────────
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
    'DEFAULT_PARSER_CLASSES': (
        'rest_framework.parsers.JSONParser',
    ),
    # Pagination is set per-view via pagination_class attribute.
    # No global default — each view that needs it declares BusinessPagination explicitly.
    'DEFAULT_PAGINATION_CLASS': None,
    'NON_FIELD_ERRORS_KEY': 'errors',
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}

# Silence DRF W001: we intentionally omit PAGE_SIZE from global settings
# since pagination is configured per-view.
SILENCED_SYSTEM_CHECKS = ['rest_framework.W001']


# ─── Simple JWT ──────────────────────────────────────────────────────────────
SIMPLE_JWT = {
    # Access token: short-lived (15 minutes)
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),

    # Refresh token: long-lived (7 days), delivered via HttpOnly cookie
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),

    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,

    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,

    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',

    # Custom token serializer will inject 'role' and 'business_id' claims
    # Configured in apps/users/serializers.py (Phase 2)
    'TOKEN_OBTAIN_SERIALIZER': 'rest_framework_simplejwt.serializers.TokenObtainPairSerializer',
}


# ─── CORS ────────────────────────────────────────────────────────────────────
CORS_ALLOWED_ORIGINS = config('CORS_ALLOWED_ORIGINS', cast=Csv(), default='http://localhost:5173')
CORS_ALLOW_CREDENTIALS = True   # Required for HttpOnly cookie delivery


# ─── Redis ───────────────────────────────────────────────────────────────────
REDIS_URL = config('REDIS_URL', default='redis://localhost:6379/0')

# Cache backend — used for API response caching
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
        'TIMEOUT': 300,  # Default TTL: 5 minutes
        'KEY_PREFIX': 'sublm',
    }
}


# ─── Celery ──────────────────────────────────────────────────────────────────
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60   # 30 minutes max per task

# Celery Beat — periodic task schedules stored in DB
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'


# ─── Cache TTLs (seconds) — used by views ────────────────────────────────────
CACHE_TTL_PLAN_LIST = 15 * 60         # 15 minutes — business admin plan list
CACHE_TTL_DASHBOARD = 5 * 60          # 5 minutes  — business dashboard stats
CACHE_TTL_SUBSCRIPTION_LIST = 5 * 60  # 5 minutes  — customer subscription list
CACHE_TTL_DISCOVERY_PLANS = 10 * 60   # 10 minutes — public plan list per business

# ─── HttpOnly Cookie ─────────────────────────────────────────────────────────
REFRESH_COOKIE_NAME = 'refresh_token'
REFRESH_COOKIE_MAX_AGE = 7 * 24 * 3600   # 7 days (matches REFRESH_TOKEN_LIFETIME)
REFRESH_COOKIE_SAMESITE = 'Lax'
REFRESH_COOKIE_HTTPONLY = True
REFRESH_COOKIE_SECURE = False             # Set True in production (HTTPS only)

# ─── API Documentation (drf-spectacular) ──────────────────────────────────
SPECTACULAR_SETTINGS = {
    'TITLE': 'Subscription Lifecycle Management Platform',
    'DESCRIPTION': (
        'Multi-tenant subscription management API. '
        'Businesses register, create plans, and monitor subscribers. '
        'Customers browse businesses, subscribe to plans, and manage their subscriptions.'
    ),
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'COMPONENT_SPLIT_REQUEST': True,
    'SCHEMA_PATH_PREFIX': '/api/v1/',
    'TAGS': [
        {'name': 'Auth',          'description': 'Authentication and token management'},
        {'name': 'Discovery',     'description': 'Public business and plan browsing (no auth required)'},
        {'name': 'Business',      'description': 'Business admin operations (role: business)'},
        {'name': 'Customer',      'description': 'Customer profile management (role: customer)'},
        {'name': 'Subscriptions', 'description': 'Subscription lifecycle actions (role: customer)'},
    ],
}

# ─── Logging (console only) ─────────────────────────────────────────────────────
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {name} → {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'WARNING',
            'propagate': False,
        },
        'apps': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'celery': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}
