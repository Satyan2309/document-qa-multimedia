import pytest
import uuid
from unittest.mock import patch, AsyncMock, MagicMock
from datetime import datetime
from app.models.schemas import ChatRequest, ChatMessage
from app.services.chat_service import _find_timestamps


# ── Timestamp extraction ───────────────────────────────────────────────────────

def test_find_timestamps_empty_segments():
    result = _find_timestamps("what is machine learning", [])
    assert result == []


def test_find_timestamps_match():
    segments = [
        {"start": 0.0, "end": 5.0, "text": "Welcome to the lecture on machine learning"},
        {"start": 5.0, "end": 10.0, "text": "Today we discuss neural networks"},
        {"start": 10.0, "end": 15.0, "text": "The weather is nice today"},
    ]
    result = _find_timestamps("machine learning neural networks", segments)
    assert len(result) == 2
    assert result[0].start_seconds == 0.0
    assert result[1].start_seconds == 5.0


def test_find_timestamps_no_match():
    segments = [{"start": 0.0, "end": 5.0, "text": "Some unrelated text here"}]
    result = _find_timestamps("quantum physics", segments)
    assert result == []


def test_find_timestamps_max_five():
    segments = [
        {"start": float(i), "end": float(i + 1), "text": f"discussion about python programming language"}
        for i in range(10)
    ]
    result = _find_timestamps("python programming", segments)
    assert len(result) <= 5


def test_find_timestamps_ignores_short_keywords():
    segments = [{"start": 0.0, "end": 5.0, "text": "the cat sat on the mat"}]
    result = _find_timestamps("on the", segments)
    assert result == []


# ── Auth service ───────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_register_creates_user(patch_db):
    from app.models.schemas import UserRegister
    from app.services.auth_service import register_user

    data = UserRegister(username="alice", email="alice@example.com", password="password123")
    result = await register_user(data)

    assert result.access_token
    assert result.username == "alice"
    assert result.token_type == "bearer"


@pytest.mark.asyncio
async def test_login_returns_token(patch_db):
    from app.models.schemas import UserRegister, UserLogin
    from app.services.auth_service import register_user, login_user

    reg_data = UserRegister(username="bob", email="bob@example.com", password="mypassword")
    await register_user(reg_data)

    login_data = UserLogin(email="bob@example.com", password="mypassword")
    result = await login_user(login_data)

    assert result.access_token
    assert result.username == "bob"


@pytest.mark.asyncio
async def test_login_invalid_raises(patch_db):
    from fastapi import HTTPException
    from app.models.schemas import UserLogin
    from app.services.auth_service import login_user

    with pytest.raises(HTTPException) as exc:
        await login_user(UserLogin(email="nobody@x.com", password="wrong"))
    assert exc.value.status_code == 401


# ── Security helpers ───────────────────────────────────────────────────────────

def test_hash_and_verify_password():
    from app.core.security import hash_password, verify_password
    hashed = hash_password("mysecret")
    assert verify_password("mysecret", hashed)
    assert not verify_password("wrong", hashed)


def test_create_access_token_decodes():
    from app.core.security import create_access_token
    from jose import jwt
    from app.core.config import get_settings
    settings = get_settings()

    token = create_access_token({"sub": "user-123"})
    payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
    assert payload["sub"] == "user-123"


# ── Document service helpers ───────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_get_user_documents_empty(patch_db):
    from app.services.document_service import get_user_documents
    docs = await get_user_documents("nonexistent-user")
    assert docs == []


@pytest.mark.asyncio
async def test_delete_nonexistent_document_raises(patch_db):
    from fastapi import HTTPException
    from app.services.document_service import delete_document

    with pytest.raises(HTTPException) as exc:
        await delete_document(str(uuid.uuid4()), str(uuid.uuid4()))
    assert exc.value.status_code == 404


@pytest.mark.asyncio
async def test_ingest_unsupported_type_raises(patch_db):
    from fastapi import HTTPException, UploadFile
    from app.services.document_service import ingest_document
    import io

    mock_file = MagicMock(spec=UploadFile)
    mock_file.content_type = "application/zip"
    mock_file.filename = "archive.zip"
    mock_file.read = AsyncMock(return_value=b"fake content")

    with pytest.raises(HTTPException) as exc:
        await ingest_document(mock_file, "user-123")
    assert exc.value.status_code == 400


# ── Health endpoint ────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_health_endpoint(client):
    resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
