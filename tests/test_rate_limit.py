from fastapi.testclient import TestClient

from app.config import Settings
from app.rate_limit import WINDOW_SECONDS, RateLimiter


def test_limiter_permite_hasta_el_limite() -> None:
    limiter = RateLimiter()
    assert all(limiter.allow("1.2.3.4", limit=3, now=float(i)) for i in range(3))
    assert limiter.allow("1.2.3.4", limit=3, now=3.0) is False


def test_limiter_aisla_por_ip() -> None:
    limiter = RateLimiter()
    assert limiter.allow("1.1.1.1", limit=1, now=0.0)
    assert limiter.allow("2.2.2.2", limit=1, now=0.0)
    assert limiter.allow("1.1.1.1", limit=1, now=1.0) is False


def test_la_ventana_se_limpia_con_el_tiempo() -> None:
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4", limit=1, now=0.0)
    assert limiter.allow("1.2.3.4", limit=1, now=WINDOW_SECONDS - 1) is False
    assert limiter.allow("1.2.3.4", limit=1, now=WINDOW_SECONDS) is True


def test_reset_limpia_el_estado() -> None:
    limiter = RateLimiter()
    assert limiter.allow("1.2.3.4", limit=1, now=0.0)
    limiter.reset()
    assert limiter.allow("1.2.3.4", limit=1, now=1.0)


def test_post_devuelve_429_al_superar_el_limite(client: TestClient, settings: Settings) -> None:
    for _ in range(settings.rate_limit_per_minute):
        response = client.post("/links", json={"target_url": "https://example.com"})
        assert response.status_code == 201
    response = client.post("/links", json={"target_url": "https://example.com"})
    assert response.status_code == 429


def test_el_redirect_no_tiene_rate_limit(client: TestClient, settings: Settings) -> None:
    code = client.post("/links", json={"target_url": "https://example.com"}).json()["code"]
    for _ in range(settings.rate_limit_per_minute + 5):
        assert client.get(f"/{code}", follow_redirects=False).status_code == 307
