from sqlalchemy.orm import Session
from sqlalchemy import delete
from app.schema.user import TokenResponse,TokenRefreshRequest
from app.models.db_model import RefreshToken
from app.services.auth.auth import create_access_token,create_refresh_token
from sqlalchemy import select
from fastapi import HTTPException
from datetime import datetime, timedelta
from dotenv import load_dotenv
from app.settings import Config

REFRESH_EXPIRE = Config.REFRESH_TOKEN_EXPIRE

class Refresh:

    def __init__(self,db:Session):
        self.db = db


    async def refresh(self, payload: TokenRefreshRequest):

        db_token = await self.db.scalar(select(RefreshToken).where(RefreshToken.token == payload.refresh_token))

        if not db_token:
            raise HTTPException(status_code=401, detail="Invalid refresh token")

        if db_token.is_revoked:
            await self.db.execute(delete(RefreshToken).where(RefreshToken.user_id == db_token.user_id))
            await self.db.commit()
            raise HTTPException(
                status_code=403,
                detail="Security breach detected. All sessions invalidated. Please login again."
            )

        if db_token.expires_at < datetime.utcnow():
            self.db.delete(db_token)
            await self.db.commit()
            raise HTTPException(status_code=401, detail="Refresh token expired")

        db_token.is_revoked = True
        user_id = db_token.user_id

        new_access_token = create_access_token({"id": str(user_id)})
        new_refresh_token = create_refresh_token({"id": str(user_id)})

        new_db_token = RefreshToken(
            token=new_refresh_token,
            user_id=user_id,
            expires_at=datetime.utcnow() + timedelta(days=REFRESH_EXPIRE),
            is_revoked=False
        )

        self.db.add(new_db_token)
        await self.db.commit()

        return TokenResponse(
            access_token=new_access_token,
            refresh_token=new_refresh_token,
            token_type="bearer"
        )
