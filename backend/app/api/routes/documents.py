from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile, status

from app.api.dependencies import DbSession
from app.schemas.document import DocumentOut
from app.services.document_service import (
    DocumentUploadError,
    create_document,
    delete_document,
    list_documents,
    process_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: Annotated[UploadFile, File()],
    db: DbSession,
) -> DocumentOut:
    try:
        document = await create_document(db, file)
    except DocumentUploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    background_tasks.add_task(process_document, document.id)
    return DocumentOut.model_validate(document)


@router.get("", response_model=list[DocumentOut])
def get_documents(db: DbSession) -> list[DocumentOut]:
    return [DocumentOut.model_validate(document) for document in list_documents(db)]


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_document(document_id: str, db: DbSession) -> None:
    if not delete_document(db, document_id):
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu")
