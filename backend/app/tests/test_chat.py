import pytest
import uuid
from unittest.mock import patch, AsyncMock
from datetime import datetime
from app.models.schemas import ChatResponse, TimestampHit


async def _get_token(client, sample_user):
    await client.post("/api/auth/register", json=sample_user)
    r = await client.post("/api/auth/login", json={
        "email": sample_user["email"], "password": sample_user["password"]
    })
    return r.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


MOCK_RESPONSE = ChatResponse(
    answer="The document discusses AI applications.",
    timestamps=[TimestampHit(start_seconds=10.0, end_seconds=25.0, text="AI applications section")],
    sources=["test.pdf"],
)


@pytest.mark.asyncio
async def test_chat_success(client, sample_user):
    token = await _get_token(client, sample_user)
    with patch("app.api.chat.answer_question", new_callable=AsyncMock, return_value=MOCK_RESPONSE):
        resp = await client.post("/api/chat/", headers=_auth(token), json={
            "document_id": str(uuid.uuid4()),
            "question": "What is this document about?",
            "history": [],
        })
    assert resp.status_code == 200
    data = resp.json()
    assert "answer" in data
    assert data["answer"] == MOCK_RESPONSE.answer


@pytest.mark.asyncio
async def test_chat_with_history(client, sample_user):
    token = await _get_token(client, sample_user)
    with patch("app.api.chat.answer_question", new_callable=AsyncMock, return_value=MOCK_RESPONSE):
        resp = await client.post("/api/chat/", headers=_auth(token), json={
            "document_id": str(uuid.uuid4()),
            "question": "Can you elaborate?",
            "history": [
                {"role": "user", "content": "What is AI?", "timestamp": datetime.utcnow().isoformat()},
                {"role": "assistant", "content": "AI is artificial intelligence.", "timestamp": datetime.utcnow().isoformat()},
            ],
        })
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_chat_requires_auth(client):
    resp = await client.post("/api/chat/", json={
        "document_id": str(uuid.uuid4()),
        "question": "hello",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_chat_missing_fields(client, sample_user):
    token = await _get_token(client, sample_user)
    resp = await client.post("/api/chat/", headers=_auth(token), json={
        "question": "missing doc id",
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_chat_stream_requires_auth(client):
    resp = await client.post("/api/chat/stream", json={
        "document_id": str(uuid.uuid4()),
        "question": "hello",
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_chat_stream_success(client, sample_user):
    token = await _get_token(client, sample_user)

    async def fake_stream(*args, **kwargs):
        yield 'data: {"token": "Hello"}\n\n'
        yield 'data: {"token": " world"}\n\n'
        yield 'data: {"done": true, "timestamps": []}\n\n'

    with patch("app.api.chat.stream_answer", return_value=fake_stream()):
        resp = await client.post("/api/chat/stream", headers=_auth(token), json={
            "document_id": str(uuid.uuid4()),
            "question": "Tell me about it",
        })
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
