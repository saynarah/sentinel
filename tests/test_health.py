from fastapi.testclient import TestClient

from sentinel.api.main import create_app
from sentinel.core.config import Settings


def test_liveness() -> None:
    app = create_app(
        Settings(environment="test"),
        lambda: False,
    )

    with TestClient(app) as client:
        response = client.get("/health/live")

        assert response.status_code == 200
        assert response.json() == {"status": "alive"}


def test_readiness() -> None:
    app = create_app(
        Settings(environment="test"),
        lambda: True,
    )

    with TestClient(app) as client:
        response = client.get("/health/ready")

        assert response.status_code == 200
        assert response.json() == {"status": "ready"}


def test_readiness_unavailable() -> None:
    app = create_app(
        Settings(environment="test"),
        lambda: False,
    )

    with TestClient(app) as client:
        response = client.get("/health/ready")

        assert response.status_code == 503
        assert response.json() == {"status": "not_ready"}
