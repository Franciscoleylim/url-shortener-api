from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import init_db
from app.routers import health, links, redirect


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


app = FastAPI(
    title="URL Shortener API",
    description="API acortadora de URLs con métricas de uso.",
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(links.router)
app.include_router(redirect.router)
