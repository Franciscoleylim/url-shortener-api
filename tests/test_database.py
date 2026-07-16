from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import get_engine, get_session, init_db, ping
from app.main import app


@pytest.fixture
def bd_temporal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    get_settings.cache_clear()
    get_engine.cache_clear()
    yield
    get_engine.cache_clear()
    get_settings.cache_clear()


def test_init_db_crea_tablas_y_get_session_funciona(bd_temporal: None) -> None:
    init_db()
    generator = get_session()
    session = next(generator)
    ping(session)
    generator.close()


def test_lifespan_inicializa_la_bd(bd_temporal: None) -> None:
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
