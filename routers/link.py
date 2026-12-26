from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from fastapi import APIRouter, status, HTTPException
from schemas.link import LinkCreate, LinkRead
from services import link_code_gen, converter
from services.rate_limit import rate_limit
from sqlmodel import Session, select, func
from app.security import get_current_user
from services.redis import redis_delete
from app.database import get_session
from models import Link, Click, User
from typing import Annotated
from fastapi import Depends
from sqlalchemy import case

SessionDep = Annotated[Session, Depends(get_session)]

links_router = APIRouter(prefix="/links",tags=["Links"])

MAX_ATTEMPTS = 3


@links_router.post("/", status_code=status.HTTP_201_CREATED, 
                   response_model=LinkRead, 
                   dependencies=[Depends(rate_limit("create_link", limit=10, window=60))],
                   )
def link_shortener(data: LinkCreate, session: SessionDep, current_user: User = Depends(get_current_user)):

    if data.alias:
        link = Link(
            url = str(data.url),
            code = data.alias,
            expires_at = data.expires_at or None,
            user_id = current_user.id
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
            expires_at = data.expires_at or None,
            user_id = current_user.id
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



@links_router.get("/{id}", status_code=status.HTTP_200_OK, dependencies=[Depends(rate_limit("link_get", limit=50, window=60)),])
def link_get(session: SessionDep, id: int, current_user: User = Depends(get_current_user)):

    link = session.get(Link, id)

    if not link or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")

    return converter.build_linkRead(link)


@links_router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(get_current_user),])
def link_delete(session: SessionDep, id: int, current_user: User = Depends(get_current_user)) -> None:

    link = session.get(Link, id)

    if not link or not link.is_active or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found")

    try:
        link.is_active = False
        session.add(link)
        session.commit()
    except SQLAlchemyError:
        session.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Link cannot be deactivated")

    redis_delete(f"link_sender:{link.code}")

    return 

@links_router.get("/{id}/stats", dependencies=[Depends(get_current_user),])
def link_stats(session: SessionDep, id: int, current_user: User = Depends(get_current_user)) -> dict[str, int]:

    link = session.get(Link, id)

    if not link or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")
    
    total = session.exec(select(func.count(Click.id)).where(Click.link_id == id)).one()

    response = {"link_id": id, "total_clicks": total}

    return response


@links_router.get("/{id}/stats/daily", dependencies=[Depends(get_current_user),])
def link_daily_stats(session: SessionDep, id: int, current_user: User = Depends(get_current_user)) -> list[dict]:
    
    link = session.get(Link, id)

    if not link or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")

    day_col = func.date(Click.clicked_at).label("day")

    statement = (select(day_col, func.count(Click.id).label("clicks")).where(Click.link_id == id).group_by(day_col).order_by(day_col))

    results = session.exec(statement).all()
    
    data = [{"date": str(row.day), "count": row.clicks} for row in results]
    
    return data



@links_router.get("/{id}/stats/referrers", dependencies=[Depends(get_current_user),])
def link_referrer_stats(session: SessionDep, id: int, current_user: User = Depends(get_current_user)) -> list[dict]:
    
    link = session.get(Link, id)

    if not link or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")

    ref_col = func.coalesce(Click.referrer, "Direct").label("referrer")

    ref_statement = (
        select(ref_col, func.count(Click.id).label("clicks"))
        .where(Click.link_id == id)
        .group_by(ref_col)
        .order_by(func.count(Click.id).desc())
    )

    ref_results = session.exec(ref_statement).all()
    
    data = [
        {"referrer": row.referrer, "count": row.clicks} for row in ref_results
    ]
    
    return data


@links_router.get("/{id}/stats/user_agent", dependencies=[Depends(get_current_user),])
def link_user_agent_stats(session: SessionDep, id: int, current_user: User = Depends(get_current_user)) -> list[dict]:
    
    link = session.get(Link, id)

    if not link or link.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Link not found!")

    device_col = case(
        (Click.user_agent.is_(None), "Unknown"),
        (Click.user_agent.ilike("%Mobile%"), "Mobile"),
        (Click.user_agent.ilike("%Android%"), "Mobile"),
        (Click.user_agent.ilike("%iPhone%"), "Mobile"),
        (Click.user_agent.ilike("%iPad%"), "Tablet"),
        (Click.user_agent.ilike("%Tablet%"), "Tablet"),
        else_="Desktop",
    ).label("device")

    device_statement = (
        select(device_col, func.count(Click.id).label("clicks"))
        .where(Click.link_id == id)
        .group_by(device_col)
        .order_by(func.count(Click.id).desc())
    )

    device_results = session.exec(device_statement).all()
    
    data = [{"device": row.device, "count": row.clicks} for row in device_results]
    
    return data