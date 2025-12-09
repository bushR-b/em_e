from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app import crud, deps

from app.database import get_db
from sqlalchemy.orm import Session
from app.models.role import Role
from app.models.user import User
from app.schemas.businesselement import BusinessElementCreate, BusinessElementInDB
from app.schemas.response import MessageResponse
from app.schemas.role import RoleCreate, RoleInDB
from app.schemas.rule import RuleCreate, RuleInDB, RuleUpdate

router = APIRouter(prefix='/admin', tags=["admin"])

@router.get("/roles", response_model=List[RoleInDB])
def get_roles(
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    return crud.get_roles(db, skip=skip, limit=limit)

@router.post("/roles", response_model=RoleInDB)
def create_role(
    role_data: RoleCreate,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    existing_role = db.query(Role).filter(Role.name == role_data.name).first()
    if existing_role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Role with this name already exists"
        )
    
    return crud.create_role(db, role_data)

@router.get("/business-elements", response_model=List[BusinessElementInDB])
def get_business_elements(
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    return crud.get_business_elements(db, skip=skip, limit=limit)

@router.post("/business-elements", response_model=BusinessElementInDB)
def create_business_element(
    element_data: BusinessElementCreate,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    existing_element = crud.get_business_element_by_name(db, element_data.name)
    if existing_element:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Business element with this name already exists"
        )
    
    return crud.create_business_element(db, element_data)

@router.get("/rules", response_model=List[RuleInDB])
def get_rules(
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100
):
    return crud.get_rules(db, skip=skip, limit=limit)

@router.get("/rules/role/{role_id}", response_model=List[RuleInDB])
def get_rules_by_role(
    role_id: int,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    return crud.get_rules_by_role(db, role_id)

@router.post("/rules", response_model=RuleInDB)
def create_rule(
    rule_data: RuleCreate,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    role = crud.get_role(db, rule_data.role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    
    element = crud.get_business_element(db, rule_data.element_id)
    if not element:
        raise HTTPException(status_code=404, detail="Business element not found")
    
    return crud.create_rule(db, rule_data)

@router.put("/rules/{rule_id}", response_model=RuleInDB)
def update_rule(
    rule_id: int,
    rule_update: RuleUpdate,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    updated_rule = crud.update_rule(db, rule_id, rule_update)
    if not updated_rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return updated_rule

@router.delete("/rules/{rule_id}", response_model=MessageResponse)
def delete_rule(
    rule_id: int,
    admin: User = Depends(deps.require_admin),
    db: Session = Depends(get_db)
):
    success = crud.delete_rule(db, rule_id)
    if not success:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {"message": "Rule deleted successfully"}
