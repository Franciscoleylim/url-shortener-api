from fastapi.testclient import TestClient
from sqlmodel import Session

from app.config import Settings
from app.schemas import LinkCreate
from app.services import links as links_service


def test_crear_link_devuelve_201_con_codigo(client: TestClient, settings: Settings) -> None:
    response = client.post("/links", json={"target_url": "https://example.com/pagina"})
    assert response.status_code == 201
    body = response.json()
    assert len(body["code"]) == settings.code_length
    assert body["short_url"] == f"http://testserver/{body['code']}"
    assert body["target_url"] == "https://example.com/pagina"
    assert body["is_active"] is True
    assert body["expires_at"] is None


def test_respuesta_no_expone_campos_internos(client: TestClient) -> None:
    response = client.post("/links", json={"target_url": "https://example.com"})
    body = response.json()
    assert "id" not in body
    assert "owner_ip" not in body


def test_url_invalida_devuelve_400(client: TestClient) -> None:
    response = client.post("/links", json={"target_url": "javascript:alert(1)"})
    assert response.status_code == 400


def test_payload_invalido_devuelve_422(client: TestClient) -> None:
    assert client.post("/links", json={}).status_code == 422
    assert client.post("/links", json={"target_url": ""}).status_code == 422
    respuesta = client.post(
        "/links", json={"target_url": "https://example.com", "expires_in_days": 0}
    )
    assert respuesta.status_code == 422


def test_expiracion_se_calcula_desde_dias(client: TestClient) -> None:
    response = client.post(
        "/links", json={"target_url": "https://example.com", "expires_in_days": 7}
    )
    assert response.status_code == 201
    assert response.json()["expires_at"] is not None


def test_desactivar_link_lo_saca_de_circulacion(session: Session, settings: Settings) -> None:
    link = links_service.create_link(
        session, settings, LinkCreate(target_url="https://example.com"), owner_ip="1.2.3.4"
    )
    assert links_service.deactivate_link(session, link.code) is not None
    assert links_service.get_active_link(session, link.code) is None
    assert links_service.deactivate_link(session, link.code) is None
