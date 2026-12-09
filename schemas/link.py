from pydantic import BaseModel, HttpUrl
from datetime import datetime

class LinkBase(BaseModel):
    url: HttpUrl
    expires_at: datetime | None = None


class LinkCreate(LinkBase):
    alias: str | None = None


class LinkRead(LinkBase):
    id: int
    code: str
    short_url: str #base url + code
    created_at: datetime