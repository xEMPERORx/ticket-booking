from sqlalchemy.orm import Session
from app.models.db_model import Role, Permission,user_roles
from app.schema.role import RoleCreate, RoleUpdate
from sqlalchemy.orm import Session
from sqlalchemy import insert, select
from fastapi import HTTPException
from app.models.db_model import Role, Permission
from app.schema.role import RoleCreate, RoleUpdate
import uuid

def get_role(db: Session, role_id: int) -> Role:
    role = db.scalar(select(Role).join(Role.permissions).where(Role.id == role_id))
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    return role

def create_role(db: Session, role: RoleCreate) -> Role:
    existing = db.scalar(select(Role).where(Role.name == role.name))
    if existing:
        raise HTTPException(status_code=400, detail="Role already exists")

    db_role = Role(name=role.name)
    db.add(db_role)
    db.commit()
    db.refresh(db_role)
    return db_role

def update_role(db: Session, role_id: int, role_update: RoleUpdate) -> Role:
    db_role = get_role(db, role_id)
    update_data = role_update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_role, key, value)
    db.commit()
    db.refresh(db_role)
    return db_role

def delete_role(db: Session, role_id: int):
    db_role = get_role(db, role_id)
    db.delete(db_role)
    db.commit()

def get_all_roles(db: Session, skip: int, limit: int):
    result = db.scalars(
        select(Role).join(Role.permissions).offset(skip).limit(limit)
    ).unique().all()
    return result

def assign_role_user(db:Session,role_id:int,user_id:uuid.UUID):
    smt = insert(user_roles).values(user_id=user_id,role_id=role_id)
    db.execute(smt)
    db.commit()

def get_permission(db: Session, permission_id: int) -> Permission:
    perm = db.scalar(select(Permission).where(Permission.id == permission_id))
    if not perm:
        raise HTTPException(status_code=404, detail="Permission not found")
    return perm

def add_permission_to_role(db: Session, role_id: int, permission_id: int) -> Role:
    role = get_role(db, role_id)
    perm = get_permission(db, permission_id)

    if perm in role.permissions:
        raise HTTPException(status_code=400, detail="Permission already assigned to role")

    role.permissions.append(perm)
    db.commit()
    db.refresh(role)
    return role

def remove_permission_from_role(db: Session, role_id: int, permission_id: int) -> Role:
    role = get_role(db, role_id)
    perm = get_permission(db, permission_id)

    if perm not in role.permissions:
        raise HTTPException(status_code=400, detail="Permission not associated with this role")

    role.permissions.remove(perm)
    db.commit()
    db.refresh(role)
    return role
