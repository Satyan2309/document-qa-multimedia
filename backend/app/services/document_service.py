import os
import uuid
import aiofiles
from datetime import datetime
from fastapi import UploadFile, HTTPException

from llama_index.core import VectorStoreIndex, Document, Settings as LlamaSettings
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.openai import OpenAIEmbedding

from openai import AsyncOpenAI

from app.core.config import get_settings
from app.core.database import get_db, get_redis
from app.models.schemas import DocumentMeta

settings = get_settings()

# Configure LlamaIndex globals
LlamaSettings.llm = OpenAI(model="gpt-4o-mini", api_key=settings.OPENAI_API_KEY)
LlamaSettings.embed_model = OpenAIEmbedding(api_key=settings.OPENAI_API_KEY)

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "audio/mpeg": "audio", "audio/wav": "audio", "audio/mp4": "audio",
    "audio/x-m4a": "audio", "audio/ogg": "audio",
    "video/mp4": "video", "video/mpeg": "video",
    "video/webm": "video", "video/quicktime": "video",
}


async def _save_upload(upload: UploadFile) -> str:
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    ext = os.path.splitext(upload.filename)[1]
    path = os.path.join(settings.UPLOAD_DIR, f"{uuid.uuid4()}{ext}")
    async with aiofiles.open(path, "wb") as f:
        await f.write(await upload.read())
    return path


async def _transcribe(file_path: str) -> tuple[str, list[dict]]:
    """Transcribe audio/video using OpenAI Whisper and return (text, segments)."""
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    with open(file_path, "rb") as f:
        response = await client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="verbose_json",
            timestamp_granularities=["segment"],
        )
    segments = [
        {"start": s.start, "end": s.end, "text": s.text}
        for s in (response.segments or [])
    ]
    return response.text, segments


async def _summarize(text: str) -> str:
    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    resp = await client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are a helpful summarization assistant. Provide a concise, structured summary."},
            {"role": "user", "content": f"Summarize the following content in 3-5 sentences:\n\n{text[:8000]}"},
        ],
        max_tokens=500,
    )
    return resp.choices[0].message.content


async def ingest_document(upload: UploadFile, user_id: str) -> DocumentMeta:
    content_type = upload.content_type or ""
    file_type = ALLOWED_TYPES.get(content_type)
    if not file_type:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {content_type}")

    file_path = await _save_upload(upload)
    file_size = os.path.getsize(file_path)

    if file_size > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        os.remove(file_path)
        raise HTTPException(status_code=413, detail="File too large")

    doc_id = str(uuid.uuid4())
    segments = []
    duration = None

    # Extract text
    if file_type == "pdf":
        from pypdf import PdfReader
        reader = PdfReader(file_path)
        raw_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    else:
        raw_text, segments = await _transcribe(file_path)
        if segments:
            duration = segments[-1]["end"]

    summary = await _summarize(raw_text) if raw_text.strip() else None

    # Build LlamaIndex — persist as JSON-serialisable node list
    llama_doc = Document(text=raw_text, metadata={"doc_id": doc_id, "filename": upload.filename})
    index = VectorStoreIndex.from_documents([llama_doc])
    # Serialise nodes so we can reconstruct the index later without a vector store
    nodes_json = [node.to_json() for node in index.docstore.docs.values()]

    db = get_db()
    await db.documents.insert_one({
        "_id": doc_id,
        "user_id": user_id,
        "filename": upload.filename,
        "file_type": file_type,
        "file_path": file_path,
        "size_bytes": file_size,
        "uploaded_at": datetime.utcnow(),
        "summary": summary,
        "transcript": raw_text,
        "segments": segments,
        "duration_seconds": duration,
        "nodes_json": nodes_json,
    })

    # Cache summary in Redis
    redis = get_redis()
    if redis and summary:
        await redis.setex(f"summary:{doc_id}", 3600, summary)

    return DocumentMeta(
        id=doc_id,
        filename=upload.filename,
        file_type=file_type,
        size_bytes=file_size,
        uploaded_at=datetime.utcnow(),
        summary=summary,
        transcript=raw_text,
        duration_seconds=duration,
    )


async def get_user_documents(user_id: str) -> list[DocumentMeta]:
    db = get_db()
    docs = await db.documents.find({"user_id": user_id}).to_list(100)
    return [
        DocumentMeta(
            id=d["_id"],
            filename=d["filename"],
            file_type=d["file_type"],
            size_bytes=d["size_bytes"],
            uploaded_at=d["uploaded_at"],
            summary=d.get("summary"),
            transcript=d.get("transcript"),
            duration_seconds=d.get("duration_seconds"),
        )
        for d in docs
    ]


async def delete_document(doc_id: str, user_id: str):
    db = get_db()
    doc = await db.documents.find_one({"_id": doc_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if os.path.exists(doc.get("file_path", "")):
        os.remove(doc["file_path"])
    await db.documents.delete_one({"_id": doc_id})
    redis = get_redis()
    if redis:
        await redis.delete(f"summary:{doc_id}")
