import os
import tempfile

os.environ.setdefault(
    "DATABASE_URL",
    "sqlite:///" + tempfile.mktemp(prefix="server-health-test-", suffix=".db"),
)
os.environ.setdefault("SECRET_KEY", "test-only-secret")
os.environ.setdefault("ALGORITHM", "HS256")
os.environ.setdefault("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
os.environ.setdefault("ENABLE_SCHEDULER", "false")

from fastapi.testclient import TestClient

from app import alert
from app.auth.utils import create_access_token, decode_token, hash_password, verify_password
from app.main import app
from app.metrics import collector


def register_and_login(client):
    registered = client.post(
        "/auth/register",
        json={"username": "rangga", "password": "strong-test-password"},
    )
    assert registered.status_code == 201

    login = client.post(
        "/auth/login",
        data={"username": "rangga", "password": "strong-test-password"},
    )
    assert login.status_code == 200
    return login.json()["access_token"]


def test_health_and_auth_flow(monkeypatch):
    monkeypatch.setattr(
        collector,
        "get_cpu",
        lambda: {"cpu_percent": 12.5, "cpu_count": 4, "cpu_freq": None},
    )

    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/metrics/cpu").status_code == 401

        token = register_and_login(client)
        response = client.get(
            "/metrics/cpu",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["cpu_percent"] == 12.5

        duplicate = client.post(
            "/auth/register",
            json={"username": "rangga", "password": "another-password"},
        )
        assert duplicate.status_code == 409


def test_password_and_token_helpers():
    hashed = hash_password("strong-test-password")
    assert verify_password("strong-test-password", hashed)
    assert not verify_password("wrong-password", hashed)
    assert decode_token(create_access_token({"sub": "rangga"})) == "rangga"


def test_alert_is_disabled_without_telegram_config(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    assert alert.check_and_alert(99, 99, 99) is False
    assert alert.check_and_alert(10, 10, 10) is False
