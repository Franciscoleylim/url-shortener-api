from datetime import UTC, datetime, timedelta

from sqlmodel import Session, select

from app.config import Settings
from app.models import Hit, Link, utcnow
from app.schemas import LinkCreate, LinkRead
from app.shortcode import generate_unique_code
from app.validators import validate_target_url

HEADER_MAX_LENGTH = 255


def create_link(session: Session, settings: Settings, data: LinkCreate, owner_ip: str) -> Link:
    target_url = validate_target_url(data.target_url, settings)
    expires_at = utcnow() + timedelta(days=data.expires_in_days) if data.expires_in_days else None
    code = generate_unique_code(settings.code_length, lambda c: code_exists(session, c))
    link = Link(code=code, target_url=target_url, expires_at=expires_at, owner_ip=owner_ip)
    session.add(link)
    session.commit()
    session.refresh(link)
    return link


def code_exists(session: Session, code: str) -> bool:
    return session.exec(select(Link).where(Link.code == code)).first() is not None


def get_active_link(session: Session, code: str) -> Link | None:
    link = session.exec(select(Link).where(Link.code == code)).first()
    if link is None or not link.is_active:
        return None
    if link.expires_at is not None and as_utc(link.expires_at) <= utcnow():
        return None
    return link


def deactivate_link(session: Session, code: str) -> Link | None:
    link = get_active_link(session, code)
    if link is None:
        return None
    link.is_active = False
    session.add(link)
    session.commit()
    return link


def register_hit(session: Session, link: Link, referer: str | None, user_agent: str | None) -> Hit:
    hit = Hit(
        link_id=link.id,
        referer=_truncate(referer),
        user_agent=_truncate(user_agent),
    )
    session.add(hit)
    session.commit()
    return hit


def build_short_url(settings: Settings, code: str) -> str:
    return f"{settings.base_url.rstrip('/')}/{code}"


def to_link_read(link: Link, settings: Settings) -> LinkRead:
    return LinkRead(
        code=link.code,
        short_url=build_short_url(settings, link.code),
        target_url=link.target_url,
        created_at=link.created_at,
        expires_at=link.expires_at,
        is_active=link.is_active,
    )


def as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _truncate(value: str | None) -> str | None:
    return value[:HEADER_MAX_LENGTH] if value else None
