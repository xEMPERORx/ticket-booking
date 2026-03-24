from sqlalchemy.orm import Session
from app.error.custom_exception import UserNotFound
from app.services.verify.utils import decode_url_safe_token
from app.models.db_model import User
from fastapi.responses import JSONResponse
from fastapi import status
from sqlalchemy import select

class VerifyMail:

    def __init__(self,db:Session):
         self.db = db

    async def verify_mail(self,token:str):
        token_data = decode_url_safe_token(token)
        user_email = token_data.get("email")

        if user_email:
            user = self.db.scalar(select(User).where(User.email == user_email))

            if not user:
                raise UserNotFound()

            setattr(user, "is_verified",True)
            self.db.commit()
            
            return JSONResponse(
                content={"message": "Account verified successfully"},
                status_code=status.HTTP_200_OK,
            )

        return JSONResponse(
            content={"message": "Error occured during verification"},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
