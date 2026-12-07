from fastapi import FastAPI, APIRouter
from routers import link

app = FastAPI()
v1_router = APIRouter()

@v1_router.get("/")
def root() -> dict[str, str]:
    return {"status": "ok"}

v1_router.include_router(link.links_router)
app.include_router(v1_router, prefix="/v1")