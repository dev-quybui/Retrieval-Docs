from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.dependencies import DbSession
from app.db.models import ChatSession, Message
from app.schemas.session import MessageOut, SessionCreate, SessionOut

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=list[SessionOut])
def get_sessions(db: DbSession) -> list[SessionOut]:
    sessions = db.scalars(select(ChatSession).order_by(ChatSession.updated_at.desc())).all()
    return [SessionOut.model_validate(session) for session in sessions]


@router.post("", response_model=SessionOut, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate, db: DbSession) -> SessionOut:
    session = ChatSession(title=payload.title or "Cuộc trò chuyện mới")
    db.add(session)
    db.commit()
    db.refresh(session)
    return SessionOut.model_validate(session)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: str, db: DbSession) -> None:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")
    db.delete(session)
    db.commit()


@router.get("/{session_id}/messages", response_model=list[MessageOut])
def get_messages(session_id: str, db: DbSession) -> list[MessageOut]:
    session = db.get(ChatSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy cuộc trò chuyện")

    messages = db.scalars(
        select(Message).where(Message.session_id == session_id).order_by(Message.created_at)
    ).all()
    return [MessageOut.model_validate(message) for message in messages]
