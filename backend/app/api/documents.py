from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.responses import FileResponse
import os
from app.core.security import get_current_user
from app.models.schemas import DocumentMeta, DocumentListResponse
from app.services.document_service import ingest_document, get_user_documents, delete_document
from app.core.database import get_db

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentMeta, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
):
    return await ingest_document(file, current_user["_id"])


@router.get("/", response_model=DocumentListResponse)
async def list_documents(current_user: dict = Depends(get_current_user)):
    docs = await get_user_documents(current_user["_id"])
    return DocumentListResponse(documents=docs)


@router.get("/{doc_id}/media")
async def serve_media(doc_id: str, current_user: dict = Depends(get_current_user)):
    """Stream the original uploaded file so the frontend media player can use it."""
    db = get_db()
    doc = await db.documents.find_one({"_id": doc_id, "user_id": current_user["_id"]})
    if not doc or not os.path.exists(doc.get("file_path", "")):
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Media file not found")
    return FileResponse(doc["file_path"])


@router.delete("/{doc_id}", status_code=204)
async def remove_document(doc_id: str, current_user: dict = Depends(get_current_user)):
    await delete_document(doc_id, current_user["_id"])
