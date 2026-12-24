from services.request_info import hash_client_ip
from services.geo import get_country_code
from urllib.parse import urlparse
import app.database as db_module
from sqlmodel import Session
from models import Click
import logging

logger = logging.getLogger(__name__)


def _cut(value: str | None, limit: int) -> str | None:
    return value[:limit] if value else None



def _referrer_host(value: str | None) -> str | None:
    if not value:
        return None
    try:
        host = urlparse(value).hostname
    except ValueError:
        return None
    return host[:253] if host else None



def record_click(link_id: int, client_ip: str | None, user_agent: str | None, referrer: str | None) -> None:
    try:
        with Session(db_module.engine) as session:
            session.add(Click(
                link_id=link_id,
                ip_hash=hash_client_ip(client_ip),
                country_code=get_country_code(client_ip),
                user_agent=_cut(user_agent, 512),
                referrer=_referrer_host(referrer),
            ))
            session.commit()
    except Exception:
        logger.exception("Click could not be recorded")