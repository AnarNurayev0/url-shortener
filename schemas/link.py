from pydantic import BaseModel, HttpUrl, field_validator
from urllib.parse import urlparse
from app.settings import settings
from datetime import datetime
import ipaddress


BASE_HOST = (urlparse(settings.base_url).hostname or "").lower()

class LinkBase(BaseModel):
    url: HttpUrl
    expires_at: datetime | None = None


class LinkCreate(LinkBase):
    alias: str | None = None

    @field_validator("url")
    @classmethod
    def check_url(cls, v: HttpUrl) -> HttpUrl:
        host = (v.host or "").lower()

        if len(str(v)) > 2048:
            raise ValueError("URL exceeds maximum length of 2048 characters")
        
        if v.username or v.password:
            raise ValueError("URLs with credentials are not allowed")

        if host == BASE_HOST:
            raise ValueError("Links to this service cannot be shortened")

        if host == "localhost" or host.endswith(".localhost"):
            raise ValueError("Local addresses are not allowed")
        
        try:
            ip = ipaddress.ip_address(host.strip("[]"))
        except ValueError:
            pass
        else:
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise ValueError("Private or reserved IP addresses are not allowed")

        return v

class LinkRead(LinkBase):
    id: int
    code: str
    short_url: str #base url + code
    created_at: datetime
    is_active: bool