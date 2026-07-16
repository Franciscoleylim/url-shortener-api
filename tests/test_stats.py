from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.config import Settings
from app.models import Hit
from app.schemas import LinkCreate
from app.services import links as links_service
from app.services import stats as stats_service


def _crear_link(client: TestClient) -> str:
    response = client.post("/links", json={"target_url": "https://example.com/destino"})
    return response.json()["code"]


def test_stats_cuenta_hits_y_ultimo_acceso(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    code = _crear_link(client)
    for _ in range(3):
        client.get(f"/{code}", follow_redirects=False)
    response = client.get(f"/links/{code}/stats", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == code
    assert body["total_hits"] == 3
    assert body["last_visited_at"] is not None
    assert len(body["daily"]) == 30
    assert body["daily"][-1]["hits"] == 3
    assert sum(dia["hits"] for dia in body["daily"]) == 3


def test_stats_sin_hits_rellena_ceros(client: TestClient, auth_headers: dict[str, str]) -> None:
    code = _crear_link(client)
    body = client.get(f"/links/{code}/stats", headers=auth_headers).json()
    assert body["total_hits"] == 0
    assert body["last_visited_at"] is None
    assert len(body["daily"]) == 30
    assert all(dia["hits"] == 0 for dia in body["daily"])


def test_stats_de_link_inexistente_devuelve_404(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    assert client.get("/links/noexiste/stats", headers=auth_headers).status_code == 404


def test_visitas_fuera_de_ventana_cuentan_en_total_pero_no_en_daily(
    session: Session, settings: Settings
) -> None:
    link = links_service.create_link(
        session, settings, LinkCreate(target_url="https://example.com"), owner_ip="1.2.3.4"
    )
    links_service.register_hit(session, link, referer=None, user_agent=None)
    hit = session.exec(select(Hit)).one()
    hit.visited_at = datetime.now(UTC) - timedelta(days=40)
    session.add(hit)
    session.commit()

    stats = stats_service.get_link_stats(session, link, today=datetime.now(UTC).date())
    assert stats.total_hits == 1
    assert stats.last_visited_at is not None
    assert sum(dia.hits for dia in stats.daily) == 0
