from app.schema.user import UserPasswordReset
from app.error.custom_exception import UserMailExist
from fastapi import BackgroundTasks
from app.services.verify import mail_config, utils
from app.settings import Config
import logging
from app.database.redis_db import redis_connect
from app.repositories.auth.user import UserRepository
from app.queue.task import send_email_bg
from app.services.ui_templates import render_password_reset_email

redis = redis_connect()

logger = logging.getLogger("todo")


class ResetPassword:

    def __init__(self,user_repo: UserRepository,bg_task:BackgroundTasks):
        self.user_repo = user_repo
        self.bg_task = bg_task

    async def send_mail(self,user_data):
        try:
            token = utils.create_url_safe_token({"email": user_data.email})

            await redis.setex(f"reset_token:{token}", 600, user_data.email)

            link = f"http://{Config.DOMAIN}/api/v1/auth/reset/password/{token}/verify"
            html = render_password_reset_email(user_data.email, link)
            message = mail_config.create_message(
                recipients=[user_data.email], subject="Reset Password", body=html
            )

            await  mail_config.mail.send_message(message)

            logger.info(f"Email sent successfully to {user_data.email}")


        except Exception as e:
            logger.error(f"Failed to send email to {user_data.email}: {str(e)}")



    async def reset_password(self,user_mail:UserPasswordReset):

        existing_user_by_email = await self.user_repo.exists_by_email(user_mail.email)
        if not existing_user_by_email:
            raise UserMailExist(user_mail.email)

        self.bg_task.add_task(self.send_mail,user_mail)

        return {
            "message":"Please Check you mail for password reset link",
        }
