from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session

from app.config import Settings, get_settings
from app.database import get_session
from app.rate_limit import enforce_rate_limit
from app.schemas import LinkCreate, LinkRead, LinkStats
from app.security import require_api_key
from app.services import links as links_service
from app.services import stats as stats_service

router = APIRouter(prefix="/links", tags=["links"])

SessionDep = Annotated[Session, Depends(get_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]

LINK_NOT_FOUND = "link no encontrado"


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=LinkRead,
    dependencies=[Depends(enforce_rate_limit)],
)
def create_short_link(
    payload: LinkCreate, request: Request, session: SessionDep, settings: SettingsDep
) -> LinkRead:
    """Acorta una URL y devuelve su código corto."""
    try:
        link = links_service.create_link(session, settings, payload, owner_ip=client_ip(request))
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return links_service.to_link_read(link, settings)


@router.get("/{code}/stats", response_model=LinkStats, dependencies=[Depends(require_api_key)])
def link_stats(code: str, session: SessionDep) -> LinkStats:
    """Devuelve las métricas de uso de un link. Requiere API key."""
    link = links_service.get_active_link(session, code)
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=LINK_NOT_FOUND)
    return stats_service.get_link_stats(session, link, today=datetime.now(UTC).date())


@router.delete(
    "/{code}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)],
)
def deactivate_short_link(code: str, session: SessionDep) -> None:
    """Desactiva un link (baja lógica). Requiere API key."""
    if links_service.deactivate_link(session, code) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=LINK_NOT_FOUND)
