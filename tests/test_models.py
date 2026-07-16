from datetime import UTC

from app.models import Hit, Link, utcnow


def test_utcnow_devuelve_fecha_con_zona_utc() -> None:
    now = utcnow()
    assert now.tzinfo == UTC


def test_link_se_crea_activo_y_sin_id() -> None:
    link = Link(code="abc1234", target_url="https://example.com", owner_ip="1.2.3.4")
    assert link.id is None
    assert link.is_active is True
    assert link.expires_at is None


def test_hit_admite_referer_y_user_agent_nulos() -> None:
    hit = Hit(link_id=1)
    assert hit.referer is None
    assert hit.user_agent is None
