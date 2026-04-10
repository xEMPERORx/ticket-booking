from typing import Annotated, List, Type
import uuid
from fastapi import Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy import select
from app.database.db import get_db
from app.models.db_model import User
from app.services.auth.auth import get_current_user
from app.models.db_model import venuadmin
from sqlalchemy.ext.asyncio import AsyncSession




class Amazing:

    def __init__(self,db:AsyncSession):
        self.db = db

    async def is_theater_admin(self, user_id: uuid.UUID, theater_id: int) -> bool:

        stmt = select(venuadmin).where(
            venuadmin.c.user_id == user_id,
            venuadmin.c.theater_id == theater_id
        )
        result = await self.db.execute(stmt)
        return result.first() is not None


async def get_amazing_service(db: Annotated[AsyncSession, Depends(get_db)]) -> Amazing:
    return Amazing(db=db)


class TheaterAccessChecker:
    def __init__(self, schema: Type[BaseModel]):
        self.schema = schema

    async def __call__(
        self,
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
        amazing: Annotated[Amazing, Depends(get_amazing_service)]
    ):
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid JSON body")

        theater_id = body.get("theater_id")

        if theater_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="theater_id is required in the payload"
            )

        is_admin = await amazing.is_theater_admin(current_user.id, theater_id)

        if not is_admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: You are not an admin for this theater."
            )

        return current_user




def role_required(roles: List[str]):
    def role_checker(current_user: User = Depends(get_current_user)):
        if not any(role.name in roles for role in current_user.roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operation not permitted"
            )
        return current_user
    return role_checker


def permission_required(required_permission: str):
    def permission_checker(current_user: User = Depends(get_current_user)):
        user_permissions = {
            perm.name
            for role in current_user.roles
            for perm in role.permissions
        }
        if required_permission not in user_permissions:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Missing required permission: {required_permission}"
            )

        return current_user
    return permission_checker
