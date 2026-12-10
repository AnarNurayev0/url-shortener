from datetime import datetime, timezone
from sqlmodel import SQLModel, Field
from typing import Optional


class Click(SQLModel, table=True):
    
    id: Optional[int] = Field(default=None, primary_key=True)
    link_id: int = Field(foreign_key="link.id", index=True)
    clicked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc),index=True)
    ip_hash: Optional[str] = Field(default=None, max_length=64)
    user_agent: Optional[str] = Field(default=None, max_length=512)
    referrer: Optional[str] = Field(default=None, max_length=2048)
    country_code: Optional[str] = Field(default=None, max_length=2)
    