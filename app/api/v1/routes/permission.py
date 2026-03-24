from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.schema.permission import PermissionCreate, PermissionUpdate, PermissionResponse
from app.services.permission.crud import (
    create_permission, get_permission, update_permission, delete_permission, get_all_permissions
)
from typing import Annotated
from app.database.db import get_db
from app.core.dependencies import permission_required


router = APIRouter(tags=['Permissions'])

@router.post("/", response_model=PermissionResponse, status_code=201,dependencies=[Depends(permission_required("permission:create"))])
async def create_new_permission(permission: PermissionCreate, db: Annotated[AsyncSession,Depends(get_db)]):
    return await create_permission(db=db, permission=permission)

@router.get("/{permission_id}", response_model=PermissionResponse,dependencies=[Depends(permission_required("permission:read.id"))])
async def read_permission(permission_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    return await get_permission(db, permission_id)

@router.put("/{permission_id}", response_model=PermissionResponse,dependencies=[Depends(permission_required("permission:update"))])
async def update_permission_endpoint(permission_id: int, permission: PermissionUpdate, db: Annotated[AsyncSession, Depends(get_db)]):
    return await update_permission(db, permission_id, permission)

@router.delete("/{permission_id}", status_code=204,dependencies=[Depends(permission_required("permission:delete"))])
async def delete_permission_endpoint(permission_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    return await delete_permission(db, permission_id)

@router.get("/", response_model=list[PermissionResponse],dependencies=[Depends(permission_required("permission:read"))])
async def read_permissions(db: Annotated[AsyncSession, Depends(get_db)],skip: int = 0, limit: int = 10):
    return await get_all_permissions(db, skip, limit)
