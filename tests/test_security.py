import os
os.environ["VULNERABLE_MODE"] = "false"
os.environ["JWT_SECRET"] = "test-secret-for-ci-only-123456"

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_safe_mode():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["vulnerable_mode"] is False

def test_path_traversal_blocked():
    r = client.get("/download", params={"file": "../secret.txt"})
    assert r.status_code in (400, 403, 404)

def test_ssrf_blocked():
    r = client.get("/fetch", params={"url": "http://127.0.0.1:8000/health"})
    assert r.status_code in (400, 403)