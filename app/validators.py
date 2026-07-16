import ipaddress
from urllib.parse import urlsplit

from app.config import Settings

ALLOWED_SCHEMES = {"http", "https"}


def validate_target_url(url: str, settings: Settings) -> str:
    normalized = url.strip()
    if not normalized:
        raise ValueError("la URL no puede estar vacía")
    if len(normalized) > settings.max_url_length:
        raise ValueError(f"la URL supera el máximo de {settings.max_url_length} caracteres")
    parsed = urlsplit(normalized)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise ValueError("solo se permiten URLs http o https")
    host = parsed.hostname
    if not host:
        raise ValueError("la URL debe incluir un host")
    _reject_ip_fuera_de_rango(host)
    _reject_host_bloqueado(host, settings)
    return normalized


def _reject_ip_fuera_de_rango(host: str) -> None:
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_reserved
        or ip.is_multicast
        or ip.is_unspecified
    ):
        raise ValueError("no se permiten IPs privadas, loopback ni reservadas como destino")


def _reject_host_bloqueado(host: str, settings: Settings) -> None:
    blocked = {blocked_host.lower() for blocked_host in settings.blocked_hosts}
    if host.lower() in blocked:
        raise ValueError("el host de destino está bloqueado")
    base_host = urlsplit(settings.base_url).hostname
    if base_host and host.lower() == base_host.lower():
        raise ValueError("no se permite acortar URLs del propio acortador")
