from celery import Celery
from celery.schedules import crontab
from tasks import celery, send_daily_reminders, generate_monthly_report

# Configure beat schedule
celery.conf.beat_schedule = {
    # Send daily reminders at 6 PM every day
    'send-daily-reminders': {
        'task': 'tasks.send_daily_reminders',
        'schedule': crontab(hour=18, minute=0),  # 6:00 PM
    },
    # Generate monthly reports on the 1st of every month at 9 AM
    'generate-monthly-reports': {
        'task': 'tasks.generate_monthly_report',
        'schedule': crontab(hour=9, minute=0, day_of_month=1),  # 1st day of month, 9:00 AM
    },
}

if __name__ == '__main__':
    print("Starting Celery worker...")
    celery.start(['worker', '--loglevel=info', '--beat'])