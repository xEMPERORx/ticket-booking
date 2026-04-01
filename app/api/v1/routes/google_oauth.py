from datetime import timedelta
from typing import Annotated
import uuid
from fastapi import Depends, Request, APIRouter
from fastapi.responses import RedirectResponse
from authlib.integrations.starlette_client import OAuth
from pytest import Session
from sqlalchemy import select
from app.database.db import get_db
from app.models.db_model import User
from app.services.auth.auth import create_access_token
from app.settings import Config


router = APIRouter()


oauth = OAuth()
oauth.register(
    name="google",
    client_id=Config.GOOGLE_CLIENT_ID,
    client_secret=Config.GOOGLE_CLIENT_SECRET,
    authorize_url="https://accounts.google.com/o/oauth2/auth",
    authorize_params={"scope": "openid email profile"},
    access_token_url="https://oauth2.googleapis.com/token",
    client_kwargs={"scope": "openid email profile"},
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration"
)


@router.get("/auth/google")
async def auth_google(request: Request):
    redirect_uri = "http://localhost:8000/auth/google/callback"
    return await oauth.google.authorize_redirect(request, redirect_uri)


@router.get("/auth/google/callback")
async def google_callback(request: Request, db: Session = Depends(get_db)):
    try:
        token = await oauth.google.authorize_access_token(request)
        user_info = token.get("userinfo") or {}
        email = user_info.get("email")

        if not email:
            return {"error": "Email not provided by Google"}

        user =  await db.scalar(select(User).where(User.email == email))


        if not user:
            suggested_username = email.split("@")[0]

            user = User(
                id=uuid.uuid4(),
                username=suggested_username,
                email=email,
                password=None,
                is_verified=True
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)

        access_token = create_access_token(
            subject={"id": str(user.id)},
            expires_delta=timedelta(minutes=Config.ACCESS_TOKEN_EXPIRE_MINUTES),
            auth_method="google"
        )
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "email": user.email,
                "username": user.username
            }
        }

    except Exception as e:
        return {"error": str(e)}
