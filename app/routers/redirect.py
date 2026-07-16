from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from app.database import get_session
from app.routers.links import LINK_NOT_FOUND
from app.services import links as links_service
from app.shortcode import is_valid_code

router = APIRouter(tags=["redirect"])

SessionDep = Annotated[Session, Depends(get_session)]


@router.get("/{code}")
def follow_short_link(code: str, request: Request, session: SessionDep) -> RedirectResponse:
    """Redirige el código corto a su URL de destino."""
    link = links_service.get_active_link(session, code) if is_valid_code(code) else None
    if link is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=LINK_NOT_FOUND)
    links_service.register_hit(
        session,
        link,
        referer=request.headers.get("referer"),
        user_agent=request.headers.get("user-agent"),
    )
    return RedirectResponse(
        link.target_url,
        status_code=status.HTTP_307_TEMPORARY_REDIRECT,
        headers={"Cache-Control": "no-store"},
    )
