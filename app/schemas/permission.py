from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum


class PermissionType(str, Enum):
    READ = "read"
    READ_ALL = "read_all"
    CREATE = "create"
    UPDATE = "update"
    UPDATE_ALL = "update_all"
    DELETE = "delete"
    DELETE_ALL = "delete_all"

class PermissionCheck(BaseModel):
    element_name: str
    permission_type: PermissionType
    resource_id: Optional[int] = None  # Для проверки owner
