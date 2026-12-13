from schemas.link import LinkRead
from app.settings import settings
from models.link import Link


def build_linkRead(link: Link) -> LinkRead:
    return LinkRead(
        id=link.id,
        code=link.code,
        short_url=f"{settings.base_url}/{link.code}",
        url=link.url,
        created_at=link.created_at,
        expires_at=link.expires_at,
        is_active=link.is_active,
    )