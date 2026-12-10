from sqlmodel import Session
from models import Click
import logging

logger = logging.getLogger(__name__)


def _cut(value: str | None, limit: int) -> str | None:
    return value[:limit] if value else None


def record_click(session: Session, link_id: int, ip_hash: str | None, user_agent: str | None, referrer: str | None, country_code: str | None) -> None:
    
    try:
        click = Click(link_id=link_id, ip_hash=_cut(ip_hash, 64), user_agent=_cut(user_agent, 512), referrer=_cut(referrer, 2048), country_code=country_code)

        session.add(click)
        session.commit()

    except Exception:

        session.rollback()
        logger.exception("Click could not be recorded")