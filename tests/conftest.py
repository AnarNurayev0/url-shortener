import os
import pytest

os.environ["DATABASE_URL"] = "postgresql://postgres:postgres@localhost:5432/url_shortener_test"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ.setdefault("BASE_URL", "http://testserver/v1")
os.environ.setdefault("IP_HASH_SECRET", "test-secret-key")

from sqlmodel import Session, SQLModel, create_engine
from fastapi.testclient import TestClient
from services.redis import redis_client
from app.database import get_session
import app.database as db_module
# from models.click import Click
# from models.link import Link
from app.main import app

test_engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
db_module.engine = test_engine

@pytest.fixture
def auth_headers(client):
    client.post(
        "/v1/auth/register",
        json={"email": "test@example.com", "password": "strongpassword123"},
    )
    login_resp = client.post(
        "/v1/auth/login",
        data={"username": "test@example.com", "password": "strongpassword123"},
    )
    token = login_resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def clean_environment():
    SQLModel.metadata.create_all(test_engine)
    redis_client.flushdb()
    yield
    SQLModel.metadata.drop_all(test_engine)
    redis_client.flushdb()


@pytest.fixture
def session():
    with Session(test_engine) as s:
        yield s


@pytest.fixture
def client(session: Session):
    def override_get_session():
        yield session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()