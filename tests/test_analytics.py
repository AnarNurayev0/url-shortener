from datetime import datetime, timezone

def test_click_recorded_and_stats_returned(client, auth_headers):

    payload = {
        "url": "https://www.python.org",
        "alias": "stats"
    }

    response = client.post("/v1/links/", json=payload, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    code = data["code"]
    link_id = data["id"]

    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://google.com"}
    client.get(f"/v1/{code}", follow_redirects=False, headers=headers)
    client.get(f"/v1/{code}", follow_redirects=False, headers=headers)

    response3 = client.get(f"/v1/links/{link_id}/stats", headers=auth_headers)
    assert response3.status_code == 200
    data2 = response3.json()
    assert data2["total_clicks"] == 2

def test_stats_nonexistent_link_returns_404(client, auth_headers):

    response = client.get(f"/v1/links/0/stats", headers=auth_headers)
    assert response.status_code == 404

def test_daily_stats_returned(client, auth_headers):
    response = client.post("/v1/links/", json={"url": "https://www.python.org", "alias": "daily-test"}, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    code = data["code"]
    link_id = data["id"]

    client.get(f"/v1/{code}", follow_redirects=False)
    client.get(f"/v1/{code}", follow_redirects=False)

    stats_res = client.get(f"/v1/links/{link_id}/stats/daily", headers=auth_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()

    today_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    assert len(stats) == 1
    assert stats[0]["date"] == today_utc
    assert stats[0]["count"] == 2


def test_referrer_stats_returned(client, auth_headers):
    response = client.post("/v1/links/", json={"url": "https://www.python.org", "alias": "ref-test"}, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    code = data["code"]
    link_id = data["id"]

    client.get(f"/v1/{code}", follow_redirects=False, headers={"Referer": "https://google.com"})
    client.get(f"/v1/{code}", follow_redirects=False, headers={"Referer": "https://google.com"})
    client.get(f"/v1/{code}", follow_redirects=False)

    stats_res = client.get(f"/v1/links/{link_id}/stats/referrers", headers=auth_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()

    assert stats == [
        {"referrer": "google.com", "count": 2},
        {"referrer": "Direct", "count": 1},
    ]


def test_user_agent_device_breakdown(client, auth_headers):
    response = client.post("/v1/links/", json={"url": "https://www.python.org", "alias": "ua-test"}, headers=auth_headers)
    assert response.status_code == 201
    data = response.json()
    code = data["code"]
    link_id = data["id"]

    client.get(
        f"/v1/{code}",
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
    )
    client.get(
        f"/v1/{code}",
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)"},
    )
    client.get(
        f"/v1/{code}",
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X)"},
    )
    client.get(
        f"/v1/{code}",
        follow_redirects=False,
        headers={"User-Agent": "Mozilla/5.0 (iPad; CPU OS 16_0 like Mac OS X)"},
    )

    stats_res = client.get(f"/v1/links/{link_id}/stats/user_agent", headers=auth_headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()

    assert len(stats) == 3
    assert stats[0] == {"device": "Desktop", "count": 2}
    assert {"device": "Mobile", "count": 1} in stats
    assert {"device": "Tablet", "count": 1} in stats