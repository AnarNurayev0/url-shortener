from schemas.link import LinkRead
from app.settings import settings
from models.link import Link

VERSION = "v1"

def build_linkRead(link: Link) -> LinkRead:
    return LinkRead(
        id=link.id,
        code=link.code,
        short_url=f"{settings.base_url}/{VERSION}/{link.code}",
        url=link.url,
        created_at=link.created_at,
        expires_at=link.expires_at,
        is_active=link.is_active,
        user_id=link.user_id
    )