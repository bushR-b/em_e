from sqlalchemy import Boolean, Column, Integer, String, DateTime, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class BusinessElement(Base):
    __tablename__ = "business_elements"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    table_name = Column(String(100), nullable=True)

    role_rules = relationship("RoleRule", back_populates="element", cascade="all, delete-orphan")