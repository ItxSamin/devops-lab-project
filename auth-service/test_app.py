from app import app

def test_health():
    client = app.test_client()
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.get_json()["service"] == "auth-service"

def test_register_missing_fields():
    client = app.test_client()
    resp = client.post("/register", json={"username": "onlyuser"})
    assert resp.status_code == 400
