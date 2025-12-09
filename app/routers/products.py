from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app import crud, deps
from app.database import get_db
from sqlalchemy.orm import Session
from app.models.user import User
from app.schemas.permission import PermissionType
from app.schemas.resource import MockResource
from app.schemas.response import MessageResponse

router = APIRouter(prefix='/products', tags=["products"])

# Mock бизнес-объекты
MOCK_PRODUCTS = [
    {"id": 1, "name": "Product 1", "description": "Description 1", "owner_id": 2, "created_at": datetime.now()},
    {"id": 2, "name": "Product 2", "description": "Description 2", "owner_id": 1, "created_at": datetime.now()},
    {"id": 3, "name": "Product 3", "description": "Description 3", "owner_id": 2, "created_at": datetime.now()},
]

MOCK_ORDERS = [
    {"id": 1, "product_id": 1, "quantity": 2, "owner_id": 2, "created_at": datetime.now()},
    {"id": 2, "product_id": 2, "quantity": 1, "owner_id": 1, "created_at": datetime.now()},
]


@router.get("/", response_model=List[MockResource])
def get_products(
    permission_check: bool = Depends(deps.check_permission_factory("products", "read")),
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение списка продуктов (только с разрешением read)"""
    # Проверяем, есть ли право на чтение всех продуктов
    can_read_all = crud.check_permission(
        db, current_user.id, "products", PermissionType.READ_ALL
    )
    
    if can_read_all:
        return MOCK_PRODUCTS
    else:
        # Возвращаем только продукты текущего пользователя
        return [p for p in MOCK_PRODUCTS if p["owner_id"] == current_user.id]

@router.get("/{product_id}", response_model=MockResource)
def get_product(
    product_id: int,
    permission_check: bool = Depends(deps.check_permission_factory("products", "read", "product_id")),
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Получение конкретного продукта"""
    # Находим продукт
    product = next((p for p in MOCK_PRODUCTS if p["id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Проверяем разрешение на чтение всех продуктов
    can_read_all = crud.check_permission(
        db, current_user.id, "products", PermissionType.READ_ALL
    )
    
    # Если нет права на чтение всех, проверяем owner
    if not can_read_all and product["owner_id"] != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions to access this resource"
        )
    
    return product

# Создание продукта
@router.post("/", response_model=MockResource)
def create_product(
    product_data: dict,
    permission_check: bool = Depends(deps.check_permission("products", "create")),
    current_user: User = Depends(deps.get_current_active_user),
):
    """Создание нового продукта"""
    new_id = max(p["id"] for p in MOCK_PRODUCTS) + 1
    new_product = {
        "id": new_id,
        "name": product_data.get("name", "New Product"),
        "description": product_data.get("description", ""),
        "owner_id": current_user.id,
        "created_at": datetime.now()
    }
    MOCK_PRODUCTS.append(new_product)
    return new_product

# Обновление продукта
@router.put("/{product_id}", response_model=MockResource)
def update_product(
    product_id: int,
    product_data: dict,
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Обновление продукта с проверкой owner"""
    
    # Находим продукт
    product = next((p for p in MOCK_PRODUCTS if p["id"] == product_id), None)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    
    # Проверяем разрешение на обновление всех продуктов
    can_update_all = crud.check_permission(
        db, current_user.id, "products", PermissionType.UPDATE_ALL
    )
    
    # Если нет права на обновление всех, проверяем owner
    if not can_update_all:
        # Проверяем обычное право на обновление
        has_update_permission = crud.check_permission(
            db, current_user.id, "products", PermissionType.UPDATE
        )
        
        if not has_update_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions to update products"
            )
        
        # Проверяем owner
        if product["owner_id"] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot update product owned by another user"
            )
    
    # Обновляем продукт
    if "name" in product_data:
        product["name"] = product_data["name"]
    if "description" in product_data:
        product["description"] = product_data["description"]
    
    return product

# Удаление продукта
@router.delete("/{product_id}", response_model=MessageResponse)
def delete_product(
    product_id: int,
    current_user: User = Depends(deps.get_current_active_user),
    db: Session = Depends(get_db)
):
    """Удаление продукта с проверкой owner"""
    from app import schemas
    
    # Находим продукт
    product_index = next((i for i, p in enumerate(MOCK_PRODUCTS) if p["id"] == product_id), None)
    if product_index is None:
        raise HTTPException(status_code=404, detail="Product not found")
    
    product = MOCK_PRODUCTS[product_index]
    
    # Проверяем разрешение на удаление всех продуктов
    can_delete_all = crud.check_permission(
        db, current_user.id, "products", PermissionType.DELETE_ALL
    )
    
    # Если нет права на удаление всех, проверяем owner
    if not can_delete_all:
        # Проверяем обычное право на удаление
        has_delete_permission = crud.check_permission(
            db, current_user.id, "products", PermissionType.DELETE
        )
        
        if not has_delete_permission:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions to delete products"
            )
        
        # Проверяем owner
        if product["owner_id"] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot delete product owned by another user"
            )
    
    # Удаляем продукт
    del MOCK_PRODUCTS[product_index]
    
    return {"message": "Product deleted successfully"}
