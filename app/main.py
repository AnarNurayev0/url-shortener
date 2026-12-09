from fastapi import FastAPI, APIRouter, Request
from services import link_code_gen
from routers import link, redicet

app = FastAPI()
v1_router = APIRouter()

# @v1_router.get("/")
# def root() -> dict[str, str]:
#     return {"status": "ok"}

# @v1_router.get("/test")
# def rand():
#     return link_code_gen.generate_code()

# @app.get("/test")
# def get_ip(request: Request):
#     client_ip = request.client.host
#     return {"ip": client_ip}

v1_router.include_router(link.links_router)
v1_router.include_router(redicet.redirect_router)
app.include_router(v1_router, prefix="/v1")