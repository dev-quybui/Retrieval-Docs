"""Điều phối chat: session, lưu message, stream retrieval events dạng SSE."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.embedder import HashingEmbedder
from app.core.retrieval_pipeline import RetrievalPipeline
from app.db.models import ChatSession, Message, utcnow
from app.schemas.chat import ChatRequest

settings = get_settings()


def sse(event: str, data: object) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _get_or_create_session(db: Session, session_id: str | None, first_message: str) -> ChatSession:
    if session_id:
        session = db.get(ChatSession, session_id)
        if session is not None:
            return session

    session = ChatSession(title=first_message.strip()[:60] or "Cuộc trò chuyện mới")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


async def stream_chat(db: Session, request: ChatRequest) -> AsyncIterator[str]:
    session = _get_or_create_session(db, request.session_id, request.message)

    message_count = db.scalar(
        select(func.count()).select_from(Message).where(Message.session_id == session.id)
    )
    if message_count == 0:
        session.title = request.message.strip()[:60] or session.title

    db.add(Message(session_id=session.id, role="user", content=request.message))
    session.updated_at = utcnow()
    db.commit()

    yield sse("session", {"session_id": session.id, "title": session.title})

    pipeline = RetrievalPipeline(
        db=db,
        embedder=HashingEmbedder(settings.embedding_dim),
        top_k=settings.top_k,
        threshold=settings.similarity_threshold,
    )

    answer_parts: list[str] = []
    citations: list[dict] = []

    async for event in pipeline.stream(request.message, request.top_k):
        if event["event"] == "citations":
            citations = event["data"]
        elif event["event"] == "token":
            answer_parts.append(event["data"]["text"])
        yield sse(event["event"], event["data"])

    answer = "".join(answer_parts).strip()
    assistant_message = Message(
        session_id=session.id,
        role="assistant",
        content=answer,
        citations=citations,
    )
    db.add(assistant_message)
    session.updated_at = utcnow()
    db.commit()
    db.refresh(assistant_message)

    yield sse(
        "done",
        {
            "session_id": session.id,
            "message_id": assistant_message.id,
        },
    )
