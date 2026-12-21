from app import app

def test_health():
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["service"] == "frontend-service"

def test_index_loads():
    client = app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"TaskFlow" in resp.data
