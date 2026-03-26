from sqlalchemy.ext.asyncio import AsyncSession
from app.error.custom_exception import UserNotFound
from app.schema.user import UserNewPassword
from app.services.auth.auth import get_password_hash
from app.services.verify.utils import decode_url_safe_token
from app.models.db_model import User
from fastapi.responses import JSONResponse
from fastapi import HTTPException, status
from sqlalchemy import select
from app.database.redis_db import redis_connect

redis = redis_connect()


class PasswordReset:

    def __init__(self,db:AsyncSession):
         self.db = db

    async def verify_password(self,token:str,user_data:UserNewPassword):
        stored_email = await redis.get(f"reset_token:{token}")
        if not stored_email:
            raise HTTPException(status_code=400, detail="Link expired or already used")

        token_data = decode_url_safe_token(token)
        user_email = token_data.get("email")

        if user_email:
            user = await self.db.scalar(select(User).where(User.email == user_email))

            if not user:
                raise UserNotFound()

            if user_data.new_password != user_data.confirm_password:
                raise HTTPException(status_code=404,detail="Password and confirm Password are not same")


            hashed_password = get_password_hash(user_data.new_password)

            setattr(user, "password",hashed_password)
            await self.db.commit()
            await redis.delete(f"reset_token:{token}")
            return JSONResponse(
                content={"message": "Account Password Reset Successfully"},
                status_code=status.HTTP_200_OK,
            )

        return JSONResponse(
            content={"message": "Error occured during Reset Password"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
