from services.request_info import get_client_ip, hash_client_ip
from fastapi import APIRouter, status, HTTPException, Request
from services.redis import redis_read, redis_write
from fastapi.responses import RedirectResponse
from services.geo import get_country_code
from datetime import datetime, timezone
from services.click import record_click
from app.database import get_session
from app.settings import settings
from typing import Annotated
from sqlmodel import Session
from fastapi import Depends
from sqlmodel import select
from models import Link
import json

SessionDep = Annotated[Session, Depends(get_session)]

redirect_router = APIRouter(tags=["Links"])


@redirect_router.get("/{code}", status_code=status.HTTP_302_FOUND)
def link_sender(code: str, session: SessionDep, request: Request):
    
    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Code was not found!")

    cache_id = f"link_sender:{code}"
    cached = redis_read(cache_id)

    if cached:
        data = json.loads(cached)
        link_id = data["id"]
        target_url = data["url"]
        print("redis used")
    else:
        statement = select(Link).where(Link.code == code)
        link = session.exec(statement).first()

        if not link:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link was not found!")

        if not link.is_active:
            raise HTTPException(status_code=status.HTTP_410_GONE, detail="Link is not available!")

        now = datetime.now(timezone.utc)

        if link.expires_at and now > link.expires_at:

            raise HTTPException(status_code=status.HTTP_410_GONE, detail="Link is expired!")

        link_id = link.id
        target_url = link.url

        ttl = 3600
        if link.expires_at:
            remaining = int((link.expires_at - now).total_seconds())
            ttl = min(ttl, remaining)

        if ttl > 0:
            redis_write(key=cache_id, value=json.dumps({"id": link_id, "url": target_url}), ttl=ttl)

    client_ip = get_client_ip(request)

    record_click(
        session=session,
        link_id=link_id,
        ip_hash=hash_client_ip(client_ip),
        user_agent=request.headers.get("user-agent"),
        referrer=request.headers.get("referer"),
        country_code=get_country_code(client_ip),
    )

    return RedirectResponse(url=target_url, status_code=status.HTTP_302_FOUND)