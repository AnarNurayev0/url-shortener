from fastapi import APIRouter, status, HTTPException, Request
from services.request_info import get_client_ip
from fastapi.responses import RedirectResponse
from datetime import datetime, timezone
from services.click import record_click
from app.database import get_session
from typing import Annotated
from sqlmodel import Session
from fastapi import Depends
from sqlmodel import select
from models import Link

SessionDep = Annotated[Session, Depends(get_session)]

redirect_router = APIRouter(tags=["Links"])


@redirect_router.get("/{code}", status_code=status.HTTP_302_FOUND)
def link_sender(code: str, session: SessionDep, request: Request):

    if not code:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Code was not found!")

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

    record_click(
        session=session,
        link_id=link_id,
        ip=get_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        referrer=request.headers.get("referer"),
    )

    return RedirectResponse(url=link.url, status_code=status.HTTP_302_FOUND)