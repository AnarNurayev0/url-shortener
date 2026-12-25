from datetime import datetime, timedelta, timezone
from services.redis import redis_client
from models.link import Link
from sqlmodel import select

def test_redirect_active_link(client, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "test"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    data = response.json()
    code = data["code"]

    response2 = client.get(f"/v1/{code}", follow_redirects=False)
    assert response2.status_code in (302, 307)
    assert response2.headers["location"].rstrip("/") == "https://www.python.org"

def test_redirect_nonexistent_code_returns_404(client):

    response = client.get(f"/v1/wrongcode", follow_redirects=False)
    assert response.status_code == 404 

def test_redirect_expired_link_fails(client, session, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "expire_test"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    data = response.json()
    code = data["code"]

    statement = select(Link).where(Link.code == code)
    link = session.exec(statement).first()

    link.expires_at = datetime.now(timezone.utc) - timedelta(minutes=5)
    session.add(link)
    session.commit()

    response = client.get(f"/v1/{code}", follow_redirects=False)
    assert response.status_code in (404, 410)

def test_redirect_populates_and_clears_redis_cache(client, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "redis_test"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    link_id = data["id"]
    code = data["code"]

    response2 = client.get(f"/v1/{code}", follow_redirects=False)
    assert response2.status_code in (302, 307)
    assert redis_client.exists(f"link_sender:{code}") == 1

    response3 = client.delete(f"/v1/links/{link_id}", headers=auth_headers)
    assert response3.status_code == 204

    assert redis_client.exists(f"link_sender:{code}") == 0

