import pytest

from app.config import Settings
from app.validators import validate_target_url


@pytest.mark.parametrize(
    "url",
    [
        "javascript:alert(1)",
        "data:text/html,<script>alert(1)</script>",
        "file:///etc/passwd",
        "ftp://example.com/archivo",
        "example.com/sin-esquema",
    ],
)
def test_rechaza_esquemas_no_permitidos(url: str, settings: Settings) -> None:
    with pytest.raises(ValueError, match="http"):
        validate_target_url(url, settings)


@pytest.mark.parametrize("url", ["", "   "])
def test_rechaza_url_vacia(url: str, settings: Settings) -> None:
    with pytest.raises(ValueError, match="vacía"):
        validate_target_url(url, settings)


def test_rechaza_url_demasiado_larga(settings: Settings) -> None:
    url = "https://example.com/" + "a" * settings.max_url_length
    with pytest.raises(ValueError, match="máximo"):
        validate_target_url(url, settings)


@pytest.mark.parametrize("url", ["https://", "http:///ruta"])
def test_rechaza_url_sin_host(url: str, settings: Settings) -> None:
    with pytest.raises(ValueError, match="host"):
        validate_target_url(url, settings)


@pytest.mark.parametrize(
    "ip",
    [
        "127.0.0.1",
        "127.8.8.8",
        "10.0.0.5",
        "192.168.1.10",
        "172.16.0.1",
        "169.254.169.254",
        "0.0.0.0",
        "224.0.0.1",
        "240.0.0.1",
        "::1",
        "fe80::1",
        "fd00::1",
    ],
)
def test_rechaza_ips_privadas_y_reservadas(ip: str, settings: Settings) -> None:
    host = f"[{ip}]" if ":" in ip else ip
    with pytest.raises(ValueError):
        validate_target_url(f"http://{host}/ruta", settings)


@pytest.mark.parametrize("host", ["localhost", "LOCALHOST", "metadata.google.internal"])
def test_rechaza_hosts_bloqueados(host: str, settings: Settings) -> None:
    with pytest.raises(ValueError, match="bloqueado"):
        validate_target_url(f"http://{host}/ruta", settings)


def test_rechaza_el_propio_acortador(settings: Settings) -> None:
    with pytest.raises(ValueError, match="acortador"):
        validate_target_url("http://testserver/abc1234", settings)


def test_acepta_url_valida_y_la_normaliza(settings: Settings) -> None:
    resultado = validate_target_url("  https://example.com/pagina?x=1  ", settings)
    assert resultado == "https://example.com/pagina?x=1"


def test_acepta_ip_publica(settings: Settings) -> None:
    assert validate_target_url("http://8.8.8.8/ruta", settings) == "http://8.8.8.8/ruta"
