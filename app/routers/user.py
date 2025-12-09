from fastapi import APIRouter, Depends, HTTPException, Request, Response

from app import crud, deps
from app.database import get_db
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.response import MessageResponse
from app.schemas.user import UserInDB, UserUpdate

router = APIRouter(prefix='/users', tags=["users"])


@router.get("/me", response_model=UserInDB)
def read_current_user(
    current_user: User = Depends(deps.get_current_active_user)
):
    return current_user

@router.put("/me", response_model=UserInDB)
def update_current_user(
    user_update: UserUpdate,
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    try:
        updated_user = crud.update_user(
            db, 
            current_user.id, 
            user_update, 
            current_user.hashed_password
        )
        if not updated_user:
            raise HTTPException(status_code=404, detail="User not found")
        return updated_user
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/me", response_model=MessageResponse)
def delete_current_user(
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    crud.delete_all_user_sessions(db, current_user.id)
    success = crud.soft_delete_user(db, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "Account deleted successfully"}