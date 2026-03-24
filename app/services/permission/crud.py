from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import HTTPException, status
from app.models.db_model import Permission
from app.schema.permission import PermissionCreate, PermissionUpdate

def get_permission(db: Session, permission_id: int) -> Permission:
    stmt = select(Permission).where(Permission.id == permission_id)
    db_permission = db.scalar(stmt)

    if not db_permission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Permission not found"
        )
    return db_permission

def create_permission(db: Session, permission: PermissionCreate) -> Permission:
    existing = db.scalar(select(Permission).where(Permission.name == permission.name))
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Permission already exists"
        )

    db_permission = Permission(name=permission.name)
    db.add(db_permission)
    db.commit()
    db.refresh(db_permission)
    return db_permission

def update_permission(db: Session, permission_id: int, permission_update: PermissionUpdate) -> Permission:
    db_permission = get_permission(db, permission_id)
    update_data = permission_update.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(db_permission, key, value)

    db.commit()
    db.refresh(db_permission)
    return db_permission

def delete_permission(db: Session, permission_id: int) -> None:
    db_permission = get_permission(db, permission_id)
    db.delete(db_permission)
    db.commit()

def get_all_permissions(db: Session, skip: int, limit: int) -> list[Permission]:
    stmt = select(Permission).offset(skip).limit(limit)
    return db.scalars(stmt).all()
