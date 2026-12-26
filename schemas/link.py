from pydantic import BaseModel, HttpUrl, field_validator
from datetime import datetime, timezone
from urllib.parse import urlparse
from app.settings import settings
import ipaddress
import re

ALIAS_PATTERN = r"[A-Za-z0-9_-]{3,30}"
RESERVED_ALIASES = {"links", "docs", "redoc", "openapi", "health", "v1"}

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

    @field_validator("alias")
    @classmethod
    def check_alias(cls, v: str | None) -> str | None:
        if v is None:
            return v

        if not re.fullmatch(ALIAS_PATTERN, v):
            raise ValueError("Alias must be 3-30 characters: letters, digits, '-' or '_'")

        if v.lower() in RESERVED_ALIASES:
            raise ValueError("This alias is reserved")

        return v

    @field_validator("expires_at")
    @classmethod
    def check_expires_at(cls, v: datetime | None) -> datetime | None:
        if v is None:
            return v

        if v.tzinfo is None or v.utcoffset() is None:
            raise ValueError("expires_at must include a timezone, e.g. 2026-12-31T23:59:00Z")

        if v <= datetime.now(timezone.utc):
            raise ValueError("expires_at must be in the future")

        return v

class LinkRead(LinkBase):
    id: int
    code: str
    short_url: str #base url + code
    created_at: datetime
    is_active: bool
    user_id: int