from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import Optional, Callable
from functools import wraps
from app import crud
from app.database import get_db
from app.utils.config import settings
from app.models.user import User
from app.schemas.permission import PermissionType

def get_current_user(
    request: Request,
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    session_id = request.cookies.get(settings.SESSION_COOKIE_NAME)
    if not session_id:
        raise credentials_exception
    
    session = crud.get_session(db, session_id=session_id)
    if not session:
        raise credentials_exception
    
    user = crud.get_user(db, session.user_id)
    if not user or not user.is_active or user.is_deleted:
        raise credentials_exception
    
    return user

def get_current_active_user(current_user: User = Depends(get_current_user)):
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def check_permission_factory(
    element_name: str,
    permission_type: str,
    resource_id_param: Optional[str] = None
):
    """
    Фабрика для создания зависимостей проверки разрешений.
    
    Args:
        element_name: Название бизнес-элемента
        permission_type: Тип разрешения (read, create, update, delete и т.д.)
        resource_id_param: Имя параметра пути, содержащего ID ресурса для проверки owner
    """
    def permission_checker(
        request: Request,
        current_user: User = Depends(get_current_active_user),
        db: Session = Depends(get_db)
    ):
      
        try:
            permission_type_enum = PermissionType(permission_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid permission type: {permission_type}"
            )
        
        # Получаем resource_id если он указан
        resource_id = None
        if resource_id_param:
            # Получаем параметр из пути запроса
            resource_id = request.path_params.get(resource_id_param)
            if resource_id:
                try:
                    resource_id = int(resource_id)
                except ValueError:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid resource ID: {resource_id}"
                    )
        
        has_permission = crud.check_permission(
            db=db,
            user_id=current_user.id,
            element_name=element_name,
            permission_type=permission_type_enum,
            resource_id=resource_id
        )
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        return True
    
    return permission_checker

def check_permission(
    element_name: str,
    permission_type: str,
    resource_id: Optional[int] = None
):
    async def permission_checker(
        current_user: User = Depends(get_current_active_user),
        db: Session = Depends(get_db)
    ):
      
        try:
            permission_type_enum = PermissionType(permission_type)
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid permission type: {permission_type}"
            )
        
        has_permission = crud.check_permission(
            db=db,
            user_id=current_user.id,
            element_name=element_name,
            permission_type=permission_type_enum,
            resource_id=resource_id
        )
        
        if not has_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        return True
    
    return permission_checker

# Функция для получения resource_id из параметров запроса
def get_resource_id(resource_id: Optional[int] = None):
    return resource_id

def require_admin(current_user: User = Depends(get_current_active_user)):
    if current_user.role_id != 1:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required"
        )
    return current_user