from fastapi.testclient import TestClient
from app.main import app

def test_health_and_home(monkeypatch):
    monkeypatch.setenv("APP_VERSION","main-a1b2c3d-1796739515")
    monkeypatch.setenv("APP_ENV","dev")
    monkeypatch.setenv("APP_BUILD_NUMBER","42")
    monkeypatch.setenv("APP_BUILD_ATTEMPT","1")
    c=TestClient(app)
    assert c.get("/health").text=="ok"
    for path in ("/","/index.html"):
        r=c.get(path)
        assert r.status_code==200 and r.headers["Cache-Control"]=="no-store"
        assert "Day 56" in r.text and "Build 42" in r.text and "main-a1b2c3d-1796739515" in r.text

def test_attempt(monkeypatch):
    c=TestClient(app)
    monkeypatch.setenv("APP_BUILD_NUMBER","42")
    monkeypatch.setenv("APP_BUILD_ATTEMPT","2")
    assert "Build 42.2" in c.get("/").text
    monkeypatch.delenv("APP_BUILD_NUMBER")
    assert "Local build" in c.get("/").text
