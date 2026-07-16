from datetime import UTC, datetime

from sqlmodel import Field, SQLModel


def utcnow() -> datetime:
    return datetime.now(UTC)


class Link(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    code: str = Field(unique=True, index=True, max_length=32)
    target_url: str = Field(max_length=2048)
    created_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime | None = Field(default=None)
    is_active: bool = Field(default=True)
    owner_ip: str = Field(max_length=45)


class Hit(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    link_id: int = Field(foreign_key="link.id", index=True)
    visited_at: datetime = Field(default_factory=utcnow)
    referer: str | None = Field(default=None, max_length=255)
    user_agent: str | None = Field(default=None, max_length=255)
