from fastapi import APIRouter, status, HTTPException, Request, BackgroundTasks, Depends
from services.redis import redis_read, redis_write
from services.request_info import get_client_ip
from fastapi.responses import RedirectResponse
from services.rate_limit import rate_limit
from datetime import datetime, timezone
from services.click import record_click
from app.database import get_session
from typing import Annotated
from sqlmodel import Session
from sqlmodel import select
from models import Link
import json
import re 

SessionDep = Annotated[Session, Depends(get_session)]

redirect_router = APIRouter(tags=["Links"])


@redirect_router.get("/{code}", status_code=status.HTTP_302_FOUND, dependencies=[Depends(rate_limit("link_sender", limit=100, window=60))])
def link_sender(code: str, session: SessionDep, request: Request, background_tasks: BackgroundTasks,):
    
    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Code was not found!")

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", code):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link was not found!")

    cache_id = f"link_sender:{code}"
    cached = redis_read(cache_id)

    if cached:
        data = json.loads(cached)
        link_id = data["id"]
        target_url = data["url"]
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

    background_tasks.add_task(
        record_click,
        link_id=link_id,
        client_ip=client_ip,
        user_agent=request.headers.get("user-agent"),
        referrer=request.headers.get("referer"),
    )

    return RedirectResponse(url=target_url, status_code=status.HTTP_302_FOUND)