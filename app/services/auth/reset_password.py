from sqlalchemy.orm import Session
from app.schema.user import UserPasswordReset
from app.models.db_model import User
from app.error.custom_exception import UserMailExist
from sqlalchemy import select,exists
from fastapi import BackgroundTasks
from app.services.verify import mail_config,utils
from app.settings import Config
import logging
from app.database.redis_db import redis_connect

redis = redis_connect()

logger = logging.getLogger("todo")


class ResetPassword:

    def __init__(self,db:Session,bg_task:BackgroundTasks):
        self.db = db
        self.bg_task = bg_task

    async def send_mail(self,user_data):
        try:
            token = utils.create_url_safe_token({"email": user_data.email})

            await redis.setex(f"reset_token:{token}", 600, user_data.email)

            link = f"http://{Config.DOMAIN}/api/v1/auth/reset/password/{token}/verify"
            html = f"""
            <h1>Reset Password</h1>
            <p>Please click this <a href="{link}">link</a> to Reset the password</p>
            """
            message = mail_config.create_message(
                recipients=[user_data.email], subject="Reset Password", body=html
            )

            await  mail_config.mail.send_message(message)

            logger.info(f"Email sent successfully to {user_data.email}")

        except Exception as e:
            logger.error(f"Failed to send email to {user_data.email}: {str(e)}")



    async def reset_password(self,user_mail:UserPasswordReset):

        existing_user_by_email = await self.db.scalar(select(exists().where(User.email == user_mail.email)))
        if not existing_user_by_email:
            raise UserMailExist(user_mail.email)

        self.bg_task.add_task(self.send_mail,user_mail)

        return {
            "message":"Please Check you mail for password reset link",
        }
