import os
from celery import Celery
from datetime import timedelta

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery = Celery(
    "task_manager",
    broker=REDIS_URL,
    backend=REDIS_URL,
)

celery.conf.beat_schedule = {
    "send-daily-overdue-summary": {
        "task": "app.utils.celery_tasks.send_daily_overdue_summary",
        "schedule": timedelta(days=1),  # every 24 hours
    }
}
celery.conf.timezone = "UTC"
