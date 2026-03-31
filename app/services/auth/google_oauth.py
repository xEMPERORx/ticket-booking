import re
import secrets
from datetime import datetime, timedelta
from urllib.parse import urlencode

import httpx
import jwt
from fastapi import HTTPException, Response

from app.repositories.auth.token import RefreshTokenRepository
from app.repositories.auth.user import UserRepository
from app.schema.user import GoogleOAuthCallbackResponse, TokenResponse, UserResponse
from app.services.auth.auth import create_access_token, create_refresh_token, get_password_hash
from app.settings import Config


class GoogleOAuthService:
    def __init__(self, user_repo: UserRepository, token_repo: RefreshTokenRepository):
        self.user_repo = user_repo
        self.token_repo = token_repo

    def _validate_config(self) -> None:
        if not Config.GOOGLE_CLIENT_ID or not Config.GOOGLE_CLIENT_SECRET:
            raise HTTPException(
                status_code=500,
                detail="Google OAuth is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
            )

    def _create_state(self) -> str:
        payload = {
            "nonce": secrets.token_urlsafe(16),
            "exp": datetime.utcnow() + timedelta(minutes=10),
        }
        return jwt.encode(payload, Config.SECRET_KEY, algorithm=Config.ALGORITHM)

    def _verify_state(self, state: str) -> None:
        try:
            jwt.decode(state, Config.SECRET_KEY, algorithms=[Config.ALGORITHM])
        except jwt.PyJWTError:
            raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")

    async def _build_unique_username(self, email: str) -> str:
        base = email.split("@")[0].strip().lower()
        base = re.sub(r"[^a-z0-9_]", "_", base)
        if not base:
            base = "google_user"

        candidate = base
        suffix = 1
        while await self.user_repo.exists_by_username(candidate):
            suffix += 1
            candidate = f"{base}_{suffix}"
        return candidate

    def get_authorization_url(self) -> dict:
        self._validate_config()
        state = self._create_state()

        params = {
            "client_id": Config.GOOGLE_CLIENT_ID,
            "redirect_uri": Config.GOOGLE_REDIRECT_URI,
            "response_type": "code",
            "scope": Config.GOOGLE_SCOPE,
            "access_type": Config.GOOGLE_ACCESS_TYPE,
            "prompt": Config.GOOGLE_PROMPT,
            "state": state,
        }

        return {
            "authorization_url": f"{Config.GOOGLE_AUTH_URI}?{urlencode(params)}",
            "state": state,
        }

    async def handle_callback(self, code: str, state: str, response: Response) -> GoogleOAuthCallbackResponse:
        self._validate_config()
        self._verify_state(state)

        async with httpx.AsyncClient(timeout=20.0) as client:
            token_response = await client.post(
                Config.GOOGLE_TOKEN_URI,
                data={
                    "code": code,
                    "client_id": Config.GOOGLE_CLIENT_ID,
                    "client_secret": Config.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": Config.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )

            if token_response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to exchange code with Google")

            token_data = token_response.json()
            access_token_google = token_data.get("access_token")
            if not access_token_google:
                raise HTTPException(status_code=400, detail="Google access token not found")

            profile_response = await client.get(
                Config.GOOGLE_USERINFO_URI,
                headers={"Authorization": f"Bearer {access_token_google}"},
            )

            if profile_response.status_code != 200:
                raise HTTPException(status_code=400, detail="Failed to fetch Google user profile")

            profile = profile_response.json()

        email = profile.get("email")
        if not email:
            raise HTTPException(status_code=400, detail="Google account email not available")

        user = await self.user_repo.get_by_email(email)
        is_new_user = False
        if not user:
            username = await self._build_unique_username(email)
            random_password = get_password_hash(secrets.token_urlsafe(24))
            user = await self.user_repo.create(
                username=username,
                email=email,
                password=random_password,
                is_verified=True,
            )
            is_new_user = True
        elif not user.is_verified:
            await self.user_repo.set_verified(user)

        local_access_token = create_access_token({"id": str(user.id)})
        local_refresh_token = create_refresh_token({"id": str(user.id)})

        refresh_expiry = datetime.utcnow() + timedelta(days=Config.REFRESH_TOKEN_EXPIRE)
        await self.token_repo.create(
            token=local_refresh_token,
            user_id=user.id,
            expires_at=refresh_expiry,
        )

        response.set_cookie(
            key="refresh_token",
            value=local_refresh_token,
            httponly=True,
            secure=False,
            samesite="lax",
            max_age=Config.REFRESH_TOKEN_EXPIRE * 24 * 60 * 60,
        )

        return GoogleOAuthCallbackResponse(
            access_token=local_access_token,
            refresh_token=local_refresh_token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
            is_new_user=is_new_user,
        )
