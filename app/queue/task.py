from datetime import datetime

from sqlalchemy import update

from app.core.config import Status
from app.database.db import SessionLocal
from app.models.db_model import Task
from app.queue.celery import app
from app.services.verify import mail_config
from app.services.verify.mail_config import create_message
from asgiref.sync import async_to_sync

@app.task()
def send_email_bg(recipients: list[str], subject: str, body: str):

    message = create_message(recipients=recipients, subject=subject, body=body)

    async_to_sync(mail_config.mail.send_message)(message)
    print("Email sent")



@app.task(name="auto_complete_expired_tasks")
def auto_complete_expired_tasks():
    db = SessionLocal()
    try:
        now = datetime.now()

        stmt = (
            update(Task)
            .where(
                Task.status == Status.PROGRESS,
                Task.end_date < now
            )
            .values(status=Status.COMPLETED)
        )

        result = db.execute(stmt)
        db.commit()
        print(f"Cleanup: {result.rowcount} tasks moved to COMPLETE.")
    except Exception as e:
        db.rollback()
        print(f"Cleanup failed: {e}")
    finally:
        db.close()
