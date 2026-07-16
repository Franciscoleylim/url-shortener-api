import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session


def test_health_responde_ok(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_devuelve_503_si_la_bd_falla(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(_session: Session) -> None:
        raise RuntimeError("db down")

    monkeypatch.setattr("app.routers.health.ping", _boom)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"detail": "database unavailable"}
