from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class SessionCreate(BaseModel):
    user_id: int
    session_id: str
    expires_at: datetime

class SessionInDB(BaseModel):
    id: int
    session_id: str
    user_id: int
    expires_at: datetime
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True