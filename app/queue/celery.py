from celery import Celery
from app.settings import Config
from celery.schedules import crontab
app = Celery(
    "app_worker",
    broker=Config.REDIS_URL,
    backend=Config.REDIS_URL
)

app.loader.override_backends['asyncio'] = 'celery_pool_asyncio.pool:TaskPool'
app.autodiscover_tasks(['app.queue.task'])
app.config_from_object("app.settings")

app.conf.update(
    beat_dburi=Config.DB_URL,
    beat_schema='celery_schema',
    worker_concurrency=20,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)

app.conf.beat_schedule = {

    "trigger-24h-reminders-every-15m": {
        "task": "trigger_reminder_checks",
        "schedule": crontab(minute="*/15"),
        "args": (24,),
    },

    "trigger-2h-reminders-every-5m": {
        "task": "trigger_reminder_checks",
        "schedule": crontab(minute="*/5"),
        "args": (2,),
    },
}

app.conf.timezone = 'Asia/Kolkata'
