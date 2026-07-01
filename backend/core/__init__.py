"""
core/__init__.py

Imports the Celery app at package initialization so that @shared_task
decorators in any app's tasks.py will correctly bind to this Celery instance.
"""

from .celery import app as celery_app

__all__ = ('celery_app',)
