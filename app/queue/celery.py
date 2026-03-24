from celery import Celery
from app.settings import Config
from celery.schedules import crontab

app = Celery()

app.autodiscover_tasks(['app.queue.task'])
app.config_from_object("app.settings")

app.conf.update(
    beat_dburi=Config.DB_URL, 
    beat_schema='celery_schema',
)

app.conf.beat_schedule = {
    'complete-expired-tasks-at-1am': {
        'task': 'auto_complete_expired_tasks',
        'schedule': crontab(hour=1,minute=0),
    },
}


app.conf.timezone = 'Asia/Kolkata'
