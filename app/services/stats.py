from collections import Counter
from datetime import date, datetime, timedelta

from sqlmodel import Session, select

from app.models import Hit, Link
from app.schemas import DailyCount, LinkStats
from app.services.links import as_utc

DAYS_WINDOW = 30


def get_link_stats(session: Session, link: Link, today: date) -> LinkStats:
    hits = session.exec(select(Hit).where(Hit.link_id == link.id)).all()
    visits = [as_utc(hit.visited_at) for hit in hits]
    return LinkStats(
        code=link.code,
        total_hits=len(visits),
        last_visited_at=max(visits, default=None),
        daily=_daily_breakdown(visits, today),
    )


def _daily_breakdown(visits: list[datetime], today: date) -> list[DailyCount]:
    counts = Counter(visit.date() for visit in visits)
    start = today - timedelta(days=DAYS_WINDOW - 1)
    days = (start + timedelta(days=offset) for offset in range(DAYS_WINDOW))
    return [DailyCount(day=day, hits=counts.get(day, 0)) for day in days]
