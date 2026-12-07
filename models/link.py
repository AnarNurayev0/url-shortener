from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class Link(SQLModel, table=True):
    
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True)
    url: str 
    created_at: datetime = Field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    is_active: bool = Field(default_factory=True)

