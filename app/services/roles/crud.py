from app.models.db_model import Role, Permission,user_roles
from app.schema.role import RoleCreate, RoleUpdate
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert, select
from fastapi import HTTPException
from app.models.db_model import Role, Permission
from app.schema.role import RoleCreate, RoleUpdate
import uuid

async def get_role(db: AsyncSession, role_id: int) -> Role:
    role = await db.scalar(select(Role).join(Role.permissions).where(Role.id == role_id))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return role

async def create_role(db: AsyncSession, role: RoleCreate) -> Role:
    existing = await db.scalar(select(Role).where(Role.name == role.name))
    if existing:
        raise HTTPException(status_code=400, detail="Role already exists")

    db_role = Role(name=role.name)
    db.add(db_role)
    await db.commit()
    await db.refresh(db_role)
    return db_role

async def update_role(db: AsyncSession, role_id: int, role_update: RoleUpdate) -> Role:
    db_role = get_role(db, role_id)
    update_data = role_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_role, key, value)
    await db.commit()
    await db.refresh(db_role)
    return db_role

async def delete_role(db: AsyncSession, role_id: int):
    db_role = get_role(db, role_id)
    db.delete(db_role)
    await db.commit()

async def get_all_roles(db: AsyncSession, skip: int, limit: int):
    result = await db.scalars(
        select(Role).join(Role.permissions).offset(skip).limit(limit)
    ).unique().all()
    return result

async def assign_role_user(db:AsyncSession,role_id:int,user_id:uuid.UUID):
    smt = insert(user_roles).values(user_id=user_id,role_id=role_id)
    await db.execute(smt)
    await db.commit()

async def get_permission(db: AsyncSession, permission_id: int) -> Permission:
    perm = await db.scalar(select(Permission).where(Permission.id == permission_id))
    if not perm:
        raise HTTPException(status_code=404, detail="Permission not found")
    return perm

async def add_permission_to_role(db: AsyncSession, role_id: int, permission_id: int) -> Role:
    role = get_role(db, role_id)
    perm = get_permission(db, permission_id)

    if perm in role.permissions:
        raise HTTPException(status_code=400, detail="Permission already assigned to role")

    role.permissions.append(perm)
    await db.commit()
    await db.refresh(role)
    return role

async def remove_permission_from_role(db: AsyncSession, role_id: int, permission_id: int) -> Role:
    role = get_role(db, role_id)
    perm = get_permission(db, permission_id)

    if perm not in role.permissions:
        raise HTTPException(status_code=400, detail="Permission not associated with this role")

    role.permissions.remove(perm)
    await db.commit()
    await db.refresh(role)
    return role
