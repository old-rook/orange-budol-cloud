import asyncio
from typing import Annotated, Any
from urllib.parse import urlparse

import asyncpg
from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse

from app.core.settings import Settings, get_settings

router = APIRouter(tags=["health"])


async def check_database(settings: Settings, timeout_seconds: float = 2.0) -> tuple[bool, str]:
    if not settings.database_url:
        return False, "DATABASE_URL is not configured"

    parsed = urlparse(settings.database_url)
    if parsed.scheme not in {"postgresql", "postgres"}:
        return False, "DATABASE_URL must use PostgreSQL"

    try:
        connection = await asyncio.wait_for(
            asyncpg.connect(settings.database_url),
            timeout=timeout_seconds,
        )
        try:
            await connection.fetchval("SELECT 1")
        finally:
            await connection.close()
    except TimeoutError:
        return False, "database connectivity timed out"
    except Exception as exc:
        return False, f"database connectivity failed: {type(exc).__name__}"

    return True, "database reachable"


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def readiness(settings: Annotated[Settings, Depends(get_settings)]) -> JSONResponse:
    ready, detail = await check_database(settings)
    payload: dict[str, Any] = {"status": "ready" if ready else "not_ready", "database": detail}
    return JSONResponse(
        status_code=status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )
