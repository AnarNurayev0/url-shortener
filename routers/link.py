from fastapi import APIRouter, status, HTTPException
from fastapi.responses import RedirectResponse
from schemas.link import LinkCreate, LinkRead
from services import link_code_gen, converter
from sqlalchemy.exc import IntegrityError
from datetime import datetime, timezone
from app.database import get_session
from typing import Annotated
from sqlmodel import Session
from fastapi import Depends
from sqlmodel import select
from models import Link

SessionDep = Annotated[Session, Depends(get_session)]

links_router = APIRouter(prefix="/links",tags=["Links"])
redirect_router = APIRouter(tags=["Links"])

MAX_ATTEMPTS = 3


@links_router.post("", status_code=status.HTTP_201_CREATED, response_model=LinkRead)
def link_shortener(data: LinkCreate, session: SessionDep):

    if data.alias:
        link = Link(
            url = str(data.url),
            code = data.alias,
            expires_at = data.expires_at or None
        )
        
        session.add(link)
        
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This code is already in use!")
        
        session.refresh(link)
        return converter.build_linkRead(link)


    for _ in range(MAX_ATTEMPTS):
        link = Link(
            url = str(data.url),
            code = link_code_gen.generate_code(),
            expires_at = data.expires_at or None
        )
        session.add(link)
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            continue

        session.refresh(link)
        return converter.build_linkRead(link)

    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="It was not possible to generate a unique code!")



@redirect_router.get("/{code}", status_code=status.HTTP_302_FOUND)
def link_sender(code: str, session: SessionDep):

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

    return RedirectResponse(url=link.url, status_code=status.HTTP_302_FOUND)
