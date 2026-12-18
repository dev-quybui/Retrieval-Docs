from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.dependencies import DbSession
from app.schemas.chat import ChatRequest
from app.services.chat_service import stream_chat

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("")
async def chat(request: ChatRequest, db: DbSession) -> StreamingResponse:
    return StreamingResponse(
        stream_chat(db, request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
