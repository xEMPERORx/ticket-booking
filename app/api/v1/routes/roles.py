from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.schema.role import RoleCreate, RoleUpdate, Role
from app.services.roles.crud import (
    create_role, get_role, update_role, delete_role, get_all_roles,
    add_permission_to_role, remove_permission_from_role,assign_role_user
)
from typing import Annotated
from app.database.db import get_db
import uuid
from app.core.dependencies import permission_required

router = APIRouter(tags=['Roles'])


@router.post("/", response_model=Role, status_code=201,dependencies=[Depends(permission_required("role:create"))])
def create_new_role(role: RoleCreate, db: Annotated[Session, Depends(get_db)]):
    return create_role(db=db, role=role)


@router.get("/{role_id}", response_model=Role,dependencies=[Depends(permission_required("role:read.id"))])
def read_role(role_id: int,  db: Annotated[Session, Depends(get_db)]):
    return get_role(db, role_id)

@router.get("/{user_id}/assign/{role_id}" , dependencies=[Depends(permission_required("role:add:user"))])
def add_role(role_id:int,user_id:uuid.UUID,db: Annotated[Session, Depends(get_db)]):
    return assign_role_user(db,role_id,user_id)

@router.put("/{role_id}", response_model=Role,dependencies=[Depends(permission_required("role:update"))])
def update_role_endpoint(role_id: int, role: RoleUpdate,  db: Annotated[Session, Depends(get_db)]):
    return update_role(db, role_id, role)

@router.delete("/{role_id}", status_code=204,dependencies=[Depends(permission_required("role:delete"))])
def delete_role_endpoint(role_id: int,  db: Annotated[Session, Depends(get_db)]):
    delete_role(db, role_id)

@router.get("/", response_model=list[Role],dependencies=[Depends(permission_required("role:read"))])
def read_roles(db: Annotated[Session, Depends(get_db)],skip: int = 0, limit: int = 10):
    return get_all_roles(db, skip, limit)

@router.post("/{role_id}/permissions/{permission_id}", response_model=Role,dependencies=[Depends(permission_required("role:add-permission"))])
def add_permission_to_role_endpoint(role_id: int, permission_id: int, db: Annotated[Session, Depends(get_db)]):
    return add_permission_to_role(db, role_id, permission_id)

@router.delete("/{role_id}/permissions/{permission_id}", response_model=Role,dependencies=[Depends(permission_required("role:delete-permission"))])
def remove_permission_from_role_endpoint(role_id: int, permission_id: int, db: Annotated[Session, Depends(get_db)]):
    return remove_permission_from_role(db, role_id, permission_id)
