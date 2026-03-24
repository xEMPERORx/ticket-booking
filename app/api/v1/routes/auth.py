from fastapi import APIRouter,Cookie, Depends, status,Response,BackgroundTasks
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.db import get_db
from app.models.db_model import User
from app.schema.user import UserNewPassword, UserPasswordReset, UserRegister, UserRegisterResponse, UserResponse, TokenResponse,TokenRefreshRequest
from app.services.auth.auth import  get_current_user
from app.services.auth import register,login,refresh,logout
from app.services.auth.reset_password import ResetPassword
from app.services.verify.mail_verify import VerifyMail
from app.services.verify.password_reset import PasswordReset


router = APIRouter(tags=["Auth"])


@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserRegister,db:Annotated[AsyncSession,Depends(get_db)],bg_task:Annotated[BackgroundTasks,BackgroundTasks()]):
    """
    Register a new user account.
    """
    return await register.RegisterUser(db,bg_task).register(user_data=user_data)

@router.get("/verify/{token}")
async def verify_user_account(token: str,db:Annotated[AsyncSession,Depends(get_db)] ):
    """
    Verify the mail via token
    """
    return await VerifyMail(db).verify_mail(token)


@router.post("/login", response_model=TokenResponse)
async def login_user(form_data: Annotated[OAuth2PasswordRequestForm,Depends()], db:Annotated[AsyncSession,Depends(get_db)],response:Response):
    """
    Authenticate a user and return a JWT access token.
    """
    return await login.LoginUser(db).login(form_data,response)


@router.post("/logout")
async def logout_user(db:Annotated[AsyncSession,Depends(get_db)],
                response:Response,
                refresh_token:Optional[str] = Cookie(None, alias="refresh_token")):
    """
    Implement the Logout Functionality
    """
    return await logout.LogoutUser(db).logout(refresh_token,response)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_access_token(payload: TokenRefreshRequest, db:Annotated[AsyncSession,Depends(get_db)]):
    """
    Use Refresh Token To get new access Token and refresh Token.
    """
    return await refresh.Refresh(db).refresh(payload=payload)


@router.post("/reset/password")
async def reset_password_mail(user_email:UserPasswordReset,db:Annotated[AsyncSession,Depends(get_db)],bg_task:Annotated[BackgroundTasks,BackgroundTasks()]):

    return await ResetPassword(db,bg_task).reset_password(user_email)


@router.post("/reset/password/{token}/verify")
async def reset_password_update(token:str,user_data:UserNewPassword,db:Annotated[AsyncSession,Depends(get_db)]):

    return await PasswordReset(db).verify_password(token,user_data)




@router.get("/user", response_model=UserResponse)
async def get_current_user_info(current_user:Annotated[User,Depends(get_current_user)]):
    """Get the currently authenticated user's information."""
    return current_user
