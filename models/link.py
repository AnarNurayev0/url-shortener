from datetime import datetime, timezone
from sqlmodel import SQLModel, Field
from typing import Optional


class Link(SQLModel, table=True):
    
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True, unique=True)
    url: str 
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    is_active: bool = Field(default=True)
    user_id: int | None = Field(default=None, foreign_key="user.id")