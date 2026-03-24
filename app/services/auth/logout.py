from sqlalchemy.orm import Session
from fastapi import Response
from app.models.db_model import RefreshToken
from sqlalchemy import delete

class LogoutUser:
    def __init__(self, db: Session):
        self.db = db

    def logout(self, refresh_token: str, response: Response):
        
        self.db.execute(
            delete(RefreshToken).where(RefreshToken.token == refresh_token)
        )
        self.db.commit()

        response.delete_cookie(
            key="refresh_token",
            httponly=True,
            secure=True,
            samesite="lax"
        )

        return {"message": "Successfully logged out"}
