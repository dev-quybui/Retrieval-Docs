from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select, text

from app import __version__
from app.api.dependencies import DbSession, get_settings
from app.db.models import Chunk, Document

router = APIRouter(tags=["health"])


@router.get("/health")
def health(db: DbSession) -> dict:
    settings = get_settings()
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {exc}") from exc

    return {
        "status": "ok",
        "app": settings.app_name,
        "version": __version__,
        "documents": db.scalar(select(func.count()).select_from(Document)) or 0,
        "chunks": db.scalar(select(func.count()).select_from(Chunk)) or 0,
    }
