from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, HTTPException, status, Response, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import AsyncGenerator, List, Dict, Any, Optional
import secrets
from app import deps, crud
from app.database import engine, get_db, Base
from app.utils.config import settings
from app.auth import create_access_token
from app.models.businesselement import *
from app.models.role import *
from app.models.rolerule import *
from app.models.session import *
from app.models.user import *
from app.schemas.businesselement import *
from app.schemas.permission import *
from app.schemas.resource import *
from app.schemas.response import *
from app.schemas.role import *
from app.schemas.rule import *
from app.schemas.session import *
from app.schemas.user import *
from app.routers.auth import router as authrouter
from app.routers.admin import router as adminrouter
from app.routers.products import router as productsrouter
from app.routers.user import router as userrouter
from app.test_data import init_test_data


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Контекстный менеджер для управления жизненным циклом приложения
    """
    
    # Создаем таблицы в БД
    Base.metadata.create_all(bind=engine)
    
    # Инициализируем тестовые данные
    db = next(get_db())
    try:
        init_test_data(db)
    finally:
        db.close()
    
    yield  # Приложение запущено и работает
    

app = FastAPI(title="Authentication & Authorization System", lifespan=lifespan)

# Проверка разрешений
@app.post("/check-permission")
def check_user_permission(
    permission_check: PermissionCheck,
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    has_permission = crud.check_permission(
        db=db,
        user_id=current_user.id,
        element_name=permission_check.element_name,
        permission_type=permission_check.permission_type,
        resource_id=permission_check.resource_id
    )
    
    return {
        "has_permission": has_permission,
        "user_id": current_user.id,
        "element": permission_check.element_name,
        "permission": permission_check.permission_type,
        "resource_id": permission_check.resource_id
    }

# Корневой роут
@app.get("/")
def read_root():
    return {
        "message": "Authentication & Authorization System",
        "version": "1.0.0",
        "documentation": "/docs",
        "endpoints": {
            "auth": {
                "register": "POST /auth/register",
                "login": "POST /auth/login",
                "logout": "POST /auth/logout"
            },
            "user": {
                "get_current": "GET /users/me",
                "update_current": "PUT /users/me",
                "delete_current": "DELETE /users/me"
            },
            "demo_resources": {
                "products": "GET /products",
                "product_detail": "GET /products/{id}",
                "create_product": "POST /products",
                "update_product": "PUT /products/{id}",
                "delete_product": "DELETE /products/{id}"
            },
            "admin": {
                "roles": "GET /admin/roles",
                "business_elements": "GET /admin/business-elements",
                "rules": "GET /admin/rules",
                "create_rule": "POST /admin/rules"
            }
        }
    }

app.include_router(adminrouter)
app.include_router(authrouter)
app.include_router(productsrouter)
app.include_router(userrouter)