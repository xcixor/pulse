from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get('/api/v1/health')
    assert resp.status_code == 200
    assert resp.json()['status'] == 'ok'


def test_seed_counties_and_create_post():
    r = client.post('/api/v1/admin/seed/counties')
    assert r.status_code == 200
    data = r.json()
    assert 'inserted' in data

    # create post
    from datetime import datetime, timezone
    import uuid
    payload = {
        "platform": "twitter",
        "platform_post_id": f"abc-{uuid.uuid4().hex[:8]}",
        "raw_text": "Test sanitary pad access",
        "created_at_platform": datetime.now(timezone.utc).isoformat(),
        "sentiment": "neutral"
    }
    pr = client.post('/api/v1/posts', json=payload)
    assert pr.status_code == 200, pr.text
    pj = pr.json()
    assert pj['platform_post_id'].startswith('abc-')

    # list sentiment data
    lr = client.get('/api/v1/sentiment_data?limit=10')
    assert lr.status_code == 200
    page = lr.json()
    assert page['total'] >= 1
