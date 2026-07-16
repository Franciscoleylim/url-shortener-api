from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings, get_settings
from app.database import get_session
from app.main import app


def _crear_link(client: TestClient) -> str:
    response = client.post("/links", json={"target_url": "https://example.com/destino"})
    return response.json()["code"]


@pytest.mark.parametrize("endpoint", ["/links/{code}/stats", "/links/{code}"])
def test_401_sin_api_key(client: TestClient, endpoint: str) -> None:
    code = _crear_link(client)
    url = endpoint.format(code=code)
    metodo = client.get if endpoint.endswith("stats") else client.delete
    assert metodo(url).status_code == 401


@pytest.mark.parametrize("endpoint", ["/links/{code}/stats", "/links/{code}"])
def test_401_con_api_key_incorrecta(client: TestClient, endpoint: str) -> None:
    code = _crear_link(client)
    url = endpoint.format(code=code)
    metodo = client.get if endpoint.endswith("stats") else client.delete
    assert metodo(url, headers={"X-API-Key": "clave-incorrecta"}).status_code == 401


def test_401_identico_sin_clave_y_con_clave_mala(client: TestClient) -> None:
    code = _crear_link(client)
    sin_clave = client.get(f"/links/{code}/stats")
    clave_mala = client.get(f"/links/{code}/stats", headers={"X-API-Key": "incorrecta"})
    assert sin_clave.status_code == clave_mala.status_code == 401
    assert sin_clave.json() == clave_mala.json()


def test_200_con_api_key_correcta(client: TestClient, auth_headers: dict[str, str]) -> None:
    code = _crear_link(client)
    assert client.get(f"/links/{code}/stats", headers=auth_headers).status_code == 200


def test_delete_desactiva_y_el_redirect_deja_de_funcionar(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    code = _crear_link(client)
    response = client.delete(f"/links/{code}", headers=auth_headers)
    assert response.status_code == 204
    assert client.get(f"/{code}", follow_redirects=False).status_code == 404


def test_delete_de_link_inexistente_devuelve_404(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    assert client.delete("/links/noexiste", headers=auth_headers).status_code == 404


def test_delete_repetido_devuelve_404(client: TestClient, auth_headers: dict[str, str]) -> None:
    code = _crear_link(client)
    client.delete(f"/links/{code}", headers=auth_headers)
    assert client.delete(f"/links/{code}", headers=auth_headers).status_code == 404


@pytest.fixture
def client_sin_api_key(session: Session) -> Iterator[TestClient]:
    settings = Settings(_env_file=None, database_url="sqlite://", api_key="")
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_settings] = lambda: settings
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_api_key_vacia_rechaza_todo(client_sin_api_key: TestClient) -> None:
    code = _crear_link(client_sin_api_key)
    response = client_sin_api_key.get(f"/links/{code}/stats", headers={"X-API-Key": ""})
    assert response.status_code == 401
