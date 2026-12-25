def test_create_short_link_success(client, auth_headers):
    
    payload = {
        "url": "https://www.python.org"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["url"].rstrip("/") == "https://www.python.org"
    assert "code" in data
    assert data["short_url"].endswith(data["code"])


def test_create_link_with_custom_alias(client, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "rand"
    }
    
    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["url"].rstrip("/") == "https://www.python.org"
    assert "code" in data
    assert data["code"] == "rand"
    assert data["short_url"].endswith("rand")

def test_create_duplicate_alias_fails(client, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "123"
    }
        
    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    assert data["url"].rstrip("/") == "https://www.python.org"
    assert "code" in data
    assert data["code"] == "123"
    assert data["short_url"].endswith("123")

    response2 = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response2.status_code in (400, 409)
    assert "detail" in response2.json()

def test_create_link_invalid_or_unsafe_url_fails(client, auth_headers):

    LINKS = ["http://2130706433/a","http://[::1]/a","http://192.168.1.5/a","https://google.com@evil.com","http://localhost:8000/abc","http://127.0.0.1/a"]

    for link in LINKS:
            
        payload = {
            "url": f"{link}"
        }

        response = client.post("/v1/links/", json=payload, headers=auth_headers)

        assert response.status_code == 422

def test_get_and_delete_link(client, auth_headers):
    payload = {
        "url": "https://www.python.org",
        "alias": "new"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response.status_code == 201
    data = response.json()
    link_id = data["id"]
    assert "code" in data
    code = data["code"]

    response2 = client.get(f"/v1/links/{link_id}", headers=auth_headers)

    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["id"] == link_id
    assert data2["code"] == code

    response3 = client.delete(f"/v1/links/{link_id}", headers=auth_headers)

    assert response3.status_code == 204

    response4 = client.delete(f"/v1/links/{link_id}", headers=auth_headers)
    assert response4.status_code == 404

    response5 = client.get(f"/v1/{code}", follow_redirects=False)
    assert response5.status_code in (404, 410)
