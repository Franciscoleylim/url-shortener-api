from datetime import date, datetime

from pydantic import BaseModel, Field


class LinkCreate(BaseModel):
    target_url: str = Field(min_length=1)
    expires_in_days: int | None = Field(default=None, ge=1, le=365)


class LinkRead(BaseModel):
    code: str
    short_url: str
    target_url: str
    created_at: datetime
    expires_at: datetime | None
    is_active: bool


class DailyCount(BaseModel):
    day: date
    hits: int


class LinkStats(BaseModel):
    code: str
    total_hits: int
    last_visited_at: datetime | None
    daily: list[DailyCount]
