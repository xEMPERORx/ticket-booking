from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.db_model import Permission
from app.schema.permission import PermissionCreate, PermissionUpdate
from sqlalchemy.ext.asyncio import AsyncSession

async def get_permission(db: AsyncSession, permission_id: int) -> Permission:
    stmt = select(Permission).where(Permission.id == permission_id)
    db_permission = await db.scalar(stmt)

    if not db_permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found"
        )
    return db_permission

async def create_permission( db: AsyncSession, permission: PermissionCreate) -> Permission:
    existing = await db.scalar(select(Permission).where(Permission.name == permission.name))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Permission already exists"
        )

    db_permission = Permission(name=permission.name)
    db.add(db_permission)
    await db.commit()
    await db.refresh(db_permission)
    return db_permission

async def update_permission(db: AsyncSession, permission_id: int, permission_update: PermissionUpdate) -> Permission:
    db_permission = await get_permission(db, permission_id)
    update_data = permission_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(db_permission, key, value)

    await db.commit()
    await db.refresh(db_permission)
    return db_permission

async def delete_permission(db: AsyncSession, permission_id: int) -> None:
    db_permission = await get_permission(db, permission_id)
    await db.delete(db_permission)
    await db.commit()

async def get_all_permissions(db: AsyncSession, skip: int, limit: int) -> list[Permission]:
    stmt = select(Permission).offset(skip).limit(limit)
    result = await db.scalars(stmt)
    return result.all()
