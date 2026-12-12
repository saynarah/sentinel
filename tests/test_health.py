from fastapi.testclient import TestClient

from sentinel.api.main import create_app
from sentinel.core.config import Settings


def test_liveness() -> None:
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/health/live")

        assert response.status_code == 200
        assert response.json() == {"status": "alive"}


def test_readiness() -> None:
    with TestClient(create_app(Settings(environment="test"))) as client:
        response = client.get("/health/ready")

        assert response.status_code == 200
        assert response.json() == {"status": "ready"}
