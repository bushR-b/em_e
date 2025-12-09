from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session
from app import crud
from app.auth import create_access_token
from app.schemas.auth import LoginRequest
from app.schemas.user import *
from app.database import get_db
from app.utils.config import settings
from app.utils.cookies import clear_auth_cookies, set_auth_cookies
from app.utils.sessions import set_session_cookie


router = APIRouter(prefix='/auth', tags=["auth"])


@router.post("/register", response_model=UserInDB)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db)
):
    """Регистрация нового пользователя"""
    # Проверяем, существует ли пользователь
    db_user = crud.get_user_by_username(db, username=user_data.username)
    if db_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )
    
    # Проверяем email, если указан
    if user_data.email:
        db_user = crud.get_user_by_email(db, email=user_data.email)
        if db_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
    
    # Создаем пользователя
    return crud.create_user(db=db, user=user_data)

@router.post("/login")
def login(
    response: Response,
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    """Вход в систему"""
    # Аутентификация
    user = crud.authenticate_user(db, login_data.email, login_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    # Создаем сессию (вместо refresh_token)
    session = crud.create_session(db, user.id)
    
    # Создаем JWT токен
    access_token = create_access_token(data={"sub": str(user.id)})
    
    # Устанавливаем сессию в куки
    set_session_cookie(response, session.session_id)
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role_id": user.role_id
        }
    }

@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    """Выход из системы"""
    # Получаем refresh токен из куки
    refresh_token = request.cookies.get(settings.REFRESH_TOKEN_COOKIE_NAME)
    
    # Отзываем refresh токен, если он есть
    if refresh_token:
        crud.revoke_refresh_token(db, refresh_token)
    
    # Очищаем куки
    clear_auth_cookies(response)
    
    return {"message": "Successfully logged out"}