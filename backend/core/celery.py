"""
Celery application configuration for the Subscription Lifecycle Management Platform.

Tasks are auto-discovered from each installed app's `tasks.py` module.
Beat schedules (expiry_checker, auto_renewal) are stored in PostgreSQL
and managed via the django_celery_beat admin interface.
"""

import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings.development')

app = Celery('subscription_platform')

# Read Celery config from Django settings — all CELERY_* keys
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-discover tasks in each app's tasks.py
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Development-only task to verify Celery is operational."""
    print(f'Celery worker is running. Request: {self.request!r}')
