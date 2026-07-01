"""
Data migration: Register Celery Beat periodic tasks.

Creates the two scheduled tasks in the django_celery_beat_periodictask table
so they are available immediately after `migrate` — no manual admin panel
configuration required.

Schedule (Asia/Kolkata timezone, matches settings.TIME_ZONE):
    auto_renewal_task     → 02:00 AM daily
    expiry_checker_task   → 02:05 AM daily (runs after auto_renewal)

Reverse migration: removes the periodic task rows (safe to re-run forward).
"""

from django.db import migrations


def create_periodic_tasks(apps, schema_editor):
    CrontabSchedule = apps.get_model('django_celery_beat', 'CrontabSchedule')
    PeriodicTask = apps.get_model('django_celery_beat', 'PeriodicTask')

    # 02:00 AM (Asia/Kolkata)
    renewal_schedule, _ = CrontabSchedule.objects.get_or_create(
        minute='0',
        hour='2',
        day_of_week='*',
        day_of_month='*',
        month_of_year='*',
        defaults={'timezone': 'Asia/Kolkata'},
    )

    # 02:05 AM (Asia/Kolkata)
    expiry_schedule, _ = CrontabSchedule.objects.get_or_create(
        minute='5',
        hour='2',
        day_of_week='*',
        day_of_month='*',
        month_of_year='*',
        defaults={'timezone': 'Asia/Kolkata'},
    )

    PeriodicTask.objects.get_or_create(
        name='Auto Renewal Task',
        defaults={
            'crontab': renewal_schedule,
            'task': 'subscriptions.auto_renewal_task',
            'enabled': True,
            'description': (
                'Renews active subscriptions with auto_renew=True at cycle boundary. '
                'Applies scheduled plan changes. Runs at 02:00 AM Asia/Kolkata.'
            ),
        },
    )

    PeriodicTask.objects.get_or_create(
        name='Expiry Checker Task',
        defaults={
            'crontab': expiry_schedule,
            'task': 'subscriptions.expiry_checker_task',
            'enabled': True,
            'description': (
                'Transitions lapsed subscriptions (auto_renew=False) to '
                'CANCELLED or EXPIRED terminal state. Runs at 02:05 AM Asia/Kolkata.'
            ),
        },
    )


def remove_periodic_tasks(apps, schema_editor):
    PeriodicTask = apps.get_model('django_celery_beat', 'PeriodicTask')
    PeriodicTask.objects.filter(
        name__in=['Auto Renewal Task', 'Expiry Checker Task']
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('subscriptions', '0001_initial'),
        ('django_celery_beat', '0019_alter_periodictasks_options'),
    ]

    operations = [
        migrations.RunPython(
            create_periodic_tasks,
            reverse_code=remove_periodic_tasks,
        ),
    ]
