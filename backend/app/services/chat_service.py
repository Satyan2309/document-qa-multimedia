import json
import asyncio
from typing import AsyncGenerator
from fastapi import HTTPException
import httpx

from llama_index.core import VectorStoreIndex, Settings as LlamaSettings
from llama_index.core.schema import TextNode
from llama_index.core import Document

from app.core.config import get_settings
from app.core.database import get_db, get_redis
from app.models.schemas import ChatRequest, ChatResponse, TimestampHit

settings = get_settings()

HF_API_URL = "https://api-inference.huggingface.co/models"


async def _load_index(doc: dict) -> VectorStoreIndex:
    """Reconstruct a VectorStoreIndex from the persisted node list."""
    nodes = [TextNode.from_json(n) for n in doc.get("nodes_json", [])]
    if not nodes:
        from llama_index.core import Document
        nodes_doc = Document(text=doc.get("transcript", ""), metadata={"filename": doc.get("filename", "")})
        return VectorStoreIndex.from_documents([nodes_doc])
    return VectorStoreIndex(nodes=nodes)


def _find_timestamps(question: str, segments: list[dict]) -> list[TimestampHit]:
    """Simple keyword-based timestamp matching on transcript segments."""
    if not segments:
        return []
    keywords = set(question.lower().split())
    hits = []
    for seg in segments:
        text_lower = seg["text"].lower()
        if any(kw in text_lower for kw in keywords if len(kw) > 3):
            hits.append(TimestampHit(
                start_seconds=seg["start"],
                end_seconds=seg["end"],
                text=seg["text"].strip(),
            ))
    return hits[:5]


async def _query_hf_llm(prompt: str) -> str:
    """Query Hugging Face LLM via Inference API."""
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{HF_API_URL}/{settings.HF_LLM_MODEL}",
            headers={"Authorization": f"Bearer {settings.HF_API_KEY}"},
            json={"inputs": prompt, "parameters": {"max_length": 512}},
        )
        if response.status_code != 200:
            raise HTTPException(status_code=500, detail=f"HF API error: {response.text}")
        result = response.json()
        if isinstance(result, list) and len(result) > 0:
            return result[0].get("generated_text", "")
        return ""


async def answer_question(req: ChatRequest, user_id: str) -> ChatResponse:
    """Non-streaming answer (used as fallback / for caching)."""
    db = get_db()
    doc = await db.documents.find_one({"_id": req.document_id, "user_id": user_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    redis = get_redis()
    cache_key = f"qa:{req.document_id}:{req.question[:80]}"
    if redis:
        cached = await redis.get(cache_key)
        if cached:
            data = json.loads(cached)
            return ChatResponse(**data)

    index = await _load_index(doc)
    query_engine = index.as_query_engine()

    response = query_engine.query(req.question)
    answer = str(response)
    sources = list({n.metadata.get("filename", "") for n in response.source_nodes if n.metadata})

    timestamps = _find_timestamps(req.question, doc.get("segments", []))

    result = ChatResponse(answer=answer, timestamps=timestamps or None, sources=sources or None)

    if redis:
        await redis.setex(cache_key, 300, result.model_dump_json())

    return result


async def stream_answer(req: ChatRequest, user_id: str) -> AsyncGenerator[str, None]:
    """Server-Sent Events streaming answer."""
    db = get_db()
    doc = await db.documents.find_one({"_id": req.document_id, "user_id": user_id})
    if not doc:
        yield f"data: {json.dumps({'error': 'Document not found'})}\n\n"
        return

    index = await _load_index(doc)
    query_engine = index.as_query_engine(streaming=True)

    full_question = req.question
    streaming_response = query_engine.query(full_question)

    full_answer = ""

    for token in streaming_response.response_gen:
        full_answer += token
        yield f"data: {json.dumps({'token': token})}\n\n"

    timestamps = _find_timestamps(req.question, doc.get("segments", []))

    yield f"data: {json.dumps({'done': True, 'timestamps': [t.model_dump() for t in timestamps]})}\n\n"

    redis = get_redis()
    if redis and full_answer:
        cache_key = f"qa:{req.document_id}:{req.question[:80]}"
        result = ChatResponse(answer=full_answer, timestamps=timestamps or None)
        await redis.setex(cache_key, 300, result.model_dump_json())
