import bcrypt
from fastapi.security import OAuth2PasswordBearer
import jwt
from datetime import datetime, timedelta, timezone
from app.settings import Config
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.db import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.error.custom_exception import InvalidToken, UserNotFound
from app.core.logg import log_function
from app.repositories.auth.user import UserRepository
import uuid

SECRET_KEY = Config.SECRET_KEY
REFRESH_SECRET_KEY = Config.REFRESH_KEY
ALGORITHM = Config.ALGORITHM
ACCESS_TOKEN_EXPIRE_MINUTES = Config.ACCESS_TOKEN_EXPIRE_MINUTES
REFRESH_EXPIRE = Config.REFRESH_TOKEN_EXPIRE


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login",refreshUrl="/api/v1/auth/refresh")

@log_function
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.
    """
    return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))


@log_function
def get_password_hash(password: str) -> str:
    """
    Hash a plain text password using bcrypt.
    """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


@log_function
def create_access_token(subject: dict , expires_delta: Optional[timedelta] = None,auth_method="password") -> str:
    """
    Create a JWT access token with an expiration time.
    """
    to_encode = subject.copy()
    if expires_delta is not None:
        expires = datetime.now(timezone.utc) + expires_delta
    else:
        expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expires, "auth_method":auth_method})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, ALGORITHM)
    return encoded_jwt


@log_function
def create_refresh_token(subject: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a Refresh JWT access token with an expiration time.
    """
    if expires_delta is not None:
        expires = datetime.now(timezone.utc) + expires_delta
    else:
        expires = datetime.now(timezone.utc) + timedelta(days=7)

    to_encode = {"exp": expires, "user": subject}
    encoded_jwt = jwt.encode(to_encode, REFRESH_SECRET_KEY, ALGORITHM)
    return encoded_jwt


@log_function
def verify_token(token: str):
    """
    Verify and decode a JWT access token.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM] if ALGORITHM else ["HS256"])
        user = payload.get("id")
        if user is None:
            return None
        return uuid.UUID(user)
    except jwt.PyJWTError:
        return None




@log_function
def verify_refresh_token(token: str):
    """
    Verify and decode a JWT Refresh access token.
    """
    try:
        payload = jwt.decode(token, REFRESH_SECRET_KEY, algorithms=[ALGORITHM] if ALGORITHM else ["HS256"])
        user = payload.get("user")
        if user['id'] is None:
            return None
        return uuid.UUID(user['id'])
    except jwt.PyJWTError:
        return None



@log_function
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
):
    """
        Dependency function to extract and verify the token from Authorization header.
    """
    user_id = verify_token(token)
    if user_id is None:
        raise InvalidToken()

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    if user is None:
        raise UserNotFound(user_id)
    return user
