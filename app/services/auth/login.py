from datetime import datetime, timedelta
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from fastapi import Response
from app.schema.user import TokenResponse
from app.models.db_model import User,RefreshToken
from app.error.custom_exception import UserNotVerified, UserUnauthenticated
from app.services.auth.auth import verify_password,create_access_token,create_refresh_token
from sqlalchemy import select
from app.settings import Config
import os
ENV = os.getenv("ENV", "development")

REFRESH_EXPIRE = Config.REFRESH_TOKEN_EXPIRE

class LoginUser:

    def __init__(self,db:Session):
        self.db = db

    async def login(self,form_data:OAuth2PasswordRequestForm,response:Response):

        user = await self.db.scalar(select(User).where(User.username == form_data.username))


        if not user or not verify_password(form_data.password, user.password):
            raise UserUnauthenticated()

        # if user.is_verified == False:
        #     raise UserNotVerified()

        access_token = create_access_token({"id":str(user.id)})
        refresh_token = create_refresh_token({"id":str(user.id)})
        response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True if ENV == "production" else False, samesite="lax", max_age=datetime.utcnow()+timedelta(days=REFRESH_EXPIRE) )

        db_token = RefreshToken(token=refresh_token,user_id=user.id,expires_at=datetime.utcnow()+timedelta(days=REFRESH_EXPIRE),is_revoked=False)
        self.db.add(db_token)
        await self.db.commit()

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
