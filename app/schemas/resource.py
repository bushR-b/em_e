from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from enum import Enum

class MockResource(BaseModel):
    id: int
    name: str
    description: str
    owner_id: int
    created_at: datetime