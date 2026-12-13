def test_click_recorded_and_stats_returned(client):

    payload = {
        "url": "https://www.python.org",
        "alias": "stats"
    }

    response = client.post("/v1/links/", json=payload)
    assert response.status_code == 201
    data = response.json()
    code = data["code"]
    link_id = data["id"]

    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://google.com"}
    client.get(f"/v1/{code}", follow_redirects=False, headers=headers)
    client.get(f"/v1/{code}", follow_redirects=False, headers=headers)

    response3 = client.get(f"/v1/links/{link_id}/stats")
    assert response3.status_code == 200
    data2 = response3.json()
    assert data2["total_clicks"] == 2

def test_stats_nonexistent_link_returns_404(client):

    response = client.get(f"/v1/links/0/stats")
    assert response.status_code == 404

