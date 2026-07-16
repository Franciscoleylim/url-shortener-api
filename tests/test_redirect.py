from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.models import Hit, Link


def _crear_link(client: TestClient, target_url: str = "https://example.com/destino") -> str:
    response = client.post("/links", json={"target_url": target_url})
    assert response.status_code == 201
    return response.json()["code"]


def test_redirect_devuelve_307_sin_cache(client: TestClient) -> None:
    code = _crear_link(client)
    response = client.get(f"/{code}", follow_redirects=False)
    assert response.status_code == 307
    assert response.headers["location"] == "https://example.com/destino"
    assert response.headers["cache-control"] == "no-store"


def test_redirect_registra_el_hit(client: TestClient, session: Session) -> None:
    code = _crear_link(client)
    client.get(
        f"/{code}",
        follow_redirects=False,
        headers={"referer": "https://google.com", "user-agent": "agente" * 100},
    )
    hits = session.exec(select(Hit)).all()
    assert len(hits) == 1
    assert hits[0].referer == "https://google.com"
    assert hits[0].user_agent is not None
    assert len(hits[0].user_agent) == 255


def test_404_identico_en_los_tres_casos(client: TestClient, session: Session) -> None:
    inexistente = client.get("/noexiste", follow_redirects=False)

    code_expirado = _crear_link(client)
    link = session.exec(select(Link).where(Link.code == code_expirado)).one()
    link.expires_at = datetime.now(UTC) - timedelta(days=1)
    session.add(link)
    session.commit()
    expirado = client.get(f"/{code_expirado}", follow_redirects=False)

    code_inactivo = _crear_link(client)
    link = session.exec(select(Link).where(Link.code == code_inactivo)).one()
    link.is_active = False
    session.add(link)
    session.commit()
    desactivado = client.get(f"/{code_inactivo}", follow_redirects=False)

    assert inexistente.status_code == expirado.status_code == desactivado.status_code == 404
    assert inexistente.json() == expirado.json() == desactivado.json()


def test_404_no_registra_hit(client: TestClient, session: Session) -> None:
    code = _crear_link(client)
    link = session.exec(select(Link).where(Link.code == code)).one()
    link.is_active = False
    session.add(link)
    session.commit()
    client.get(f"/{code}", follow_redirects=False)
    assert session.exec(select(Hit)).all() == []


def test_codigo_con_formato_invalido_devuelve_404(client: TestClient) -> None:
    assert client.get("/ab", follow_redirects=False).status_code == 404
    assert client.get("/abc!123", follow_redirects=False).status_code == 404
