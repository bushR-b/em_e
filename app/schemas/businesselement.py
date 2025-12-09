from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class BusinessElementBase(BaseModel):
    name: str
    description: Optional[str] = None
    table_name: Optional[str] = None

class BusinessElementCreate(BusinessElementBase):
    pass

class BusinessElementInDB(BusinessElementBase):
    id: int
    
    class Config:
        from_attributes = True