from fastapi import APIRouter, status, HTTPException
from schemas.link import LinkCreate, LinkRead
from services import link_code_gen, converter
from sqlmodel import Session, select, func
from sqlalchemy.exc import IntegrityError
from app.database import get_session
from models import Link, Click
from typing import Annotated
from sqlmodel import Session
from fastapi import Depends

SessionDep = Annotated[Session, Depends(get_session)]

links_router = APIRouter(prefix="/links",tags=["Links"])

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


@links_router.get("/{id}/stats")
def link_stats(session: SessionDep, id: int) -> dict[str, int]:
    
    link = session.get(Link, id)

    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")
    
    total = session.exec(select(func.count(Click.id)).where(Click.link_id == id)).one()

    response = {"link_id": id, "total_clicks": total}

    return response


@links_router.get("/{id}/stats/daily")
def link_stats(session: SessionDep, id: int) -> list[dict]:
    
    link = session.get(Link, id)

    if not link:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")

    day_col = func.date(Click.clicked_at).label("day")

    statement = (select(day_col, func.count(Click.id).label("clicks")).where(Click.link_id == id).group_by(day_col).order_by(day_col))

    results = session.exec(statement).all()
    
    data = [{"date": str(row.day), "count": row.clicks} for row in results]
    
    return data