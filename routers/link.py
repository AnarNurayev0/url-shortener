from fastapi import APIRouter, status
from schemas.link import LinkCreate, LinkRead

links_router = APIRouter(prefix="/links", tags=["Links"])


@links_router.post("/", status_code=status.HTTP_201_CREATED)
def link_shortener(data: LinkCreate):
    return data