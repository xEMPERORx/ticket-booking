from datetime import datetime, timedelta
from fastapi.security import OAuth2PasswordRequestForm
from fastapi import Response
from app.schema.user import TokenResponse
from app.error.custom_exception import UserUnauthenticated
from app.services.auth.auth import verify_password,create_access_token,create_refresh_token
from app.settings import Config
from app.repositories.auth.user import UserRepository
from app.repositories.auth.token import RefreshTokenRepository
import os
ENV = os.getenv("ENV", "development")

REFRESH_EXPIRE = Config.REFRESH_TOKEN_EXPIRE

class LoginUser:

    def __init__(self, user_repo: UserRepository, token_repo: RefreshTokenRepository):
        self.user_repo = user_repo
        self.token_repo = token_repo

    async def login(self,form_data:OAuth2PasswordRequestForm,response:Response):

        user = await self.user_repo.get_by_username(form_data.username)


        if not user or not verify_password(form_data.password, user.password):
            raise UserUnauthenticated()
        
        if user.is_verified == False:
            raise UserNotVerified()

        # if user.is_verified == False:
        #     raise UserNotVerified()

        access_token = create_access_token({"id":str(user.id)})
        refresh_token = create_refresh_token({"id":str(user.id)})
        response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=True if ENV == "production" else False, samesite="lax", max_age=datetime.utcnow()+timedelta(days=REFRESH_EXPIRE) )

        await self.token_repo.create(
            token=refresh_token,
            user_id=user.id,
            expires_at=datetime.utcnow()+timedelta(days=REFRESH_EXPIRE),
        )

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer"
        )
