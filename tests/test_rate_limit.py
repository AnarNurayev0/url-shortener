def test_create_link_rate_limit_exceeded(client, auth_headers):

    payload = {
        "url": "https://www.python.org"
    }

    for _ in range(10):

        response = client.post("/v1/links/", json=payload, headers=auth_headers)

        assert response.status_code == 201

    response2 = client.post("/v1/links/", json=payload, headers=auth_headers)

    assert response2.status_code == 429
    assert "retry-after" in response2.headers