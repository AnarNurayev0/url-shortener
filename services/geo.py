from geoip2.errors import AddressNotFoundError
from app.settings import settings
import geoip2.database
import logging

logger = logging.getLogger(__name__)

_reader = None
if settings.geoip_db_path:
    try:
        _reader = geoip2.database.Reader(settings.geoip_db_path)
    except Exception:
        logger.exception("GeoIP database could not be opened")


def get_country_code(ip: str | None) -> str | None:
    if _reader is None or not ip:
        return None
    try:
        return _reader.country(ip).country.iso_code
    except (AddressNotFoundError, ValueError):
        return None