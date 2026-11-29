import pytest
from fastapi.testclient import TestClient

from app.core.settings import Settings, get_settings
from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health_does_not_require_database(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_missing_database_without_secrets(client: TestClient) -> None:
    settings = Settings(database_url="")
    app.dependency_overrides[get_settings] = lambda: settings

    try:
        response = client.get("/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "DATABASE_URL is not configured",
    }
