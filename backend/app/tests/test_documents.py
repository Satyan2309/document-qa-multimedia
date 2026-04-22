import pytest
import io
import uuid
from datetime import datetime
from unittest.mock import patch, AsyncMock


async def _get_token(client, sample_user):
    await client.post("/api/auth/register", json=sample_user)
    r = await client.post("/api/auth/login", json={
        "email": sample_user["email"], "password": sample_user["password"]
    })
    return r.json()["access_token"]


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


MOCK_META = {
    "id": str(uuid.uuid4()),
    "filename": "test.pdf",
    "file_type": "pdf",
    "size_bytes": 1024,
    "uploaded_at": datetime.utcnow(),
    "summary": "A test summary.",
    "transcript": "Hello world content.",
    "duration_seconds": None,
}


@pytest.mark.asyncio
async def test_upload_pdf(client, sample_user):
    token = await _get_token(client, sample_user)
    from app.models.schemas import DocumentMeta
    with patch("app.api.documents.ingest_document", new_callable=AsyncMock,
               return_value=DocumentMeta(**MOCK_META)):
        resp = await client.post(
            "/api/documents/upload",
            headers=_auth(token),
            files={"file": ("test.pdf", io.BytesIO(b"%PDF-1.4 content"), "application/pdf")},
        )
    assert resp.status_code == 201
    data = resp.json()
    assert data["filename"] == "test.pdf"
    assert data["file_type"] == "pdf"


@pytest.mark.asyncio
async def test_upload_requires_auth(client):
    resp = await client.post(
        "/api/documents/upload",
        files={"file": ("test.pdf", io.BytesIO(b"content"), "application/pdf")},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_list_documents_empty(client, sample_user):
    token = await _get_token(client, sample_user)
    with patch("app.api.documents.get_user_documents", new_callable=AsyncMock, return_value=[]):
        resp = await client.get("/api/documents/", headers=_auth(token))
    assert resp.status_code == 200
    assert resp.json()["documents"] == []


@pytest.mark.asyncio
async def test_list_documents(client, sample_user):
    token = await _get_token(client, sample_user)
    from app.models.schemas import DocumentMeta
    docs = [DocumentMeta(**MOCK_META)]
    with patch("app.api.documents.get_user_documents", new_callable=AsyncMock, return_value=docs):
        resp = await client.get("/api/documents/", headers=_auth(token))
    assert resp.status_code == 200
    assert len(resp.json()["documents"]) == 1


@pytest.mark.asyncio
async def test_delete_document(client, sample_user):
    token = await _get_token(client, sample_user)
    doc_id = str(uuid.uuid4())
    with patch("app.api.documents.delete_document", new_callable=AsyncMock):
        resp = await client.delete(f"/api/documents/{doc_id}", headers=_auth(token))
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_delete_requires_auth(client):
    resp = await client.delete(f"/api/documents/{uuid.uuid4()}")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_serve_media_not_found(client, sample_user):
    token = await _get_token(client, sample_user)
    resp = await client.get(f"/api/documents/{uuid.uuid4()}/media", headers=_auth(token))
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_serve_media_requires_auth(client):
    resp = await client.get(f"/api/documents/{uuid.uuid4()}/media")
    assert resp.status_code == 401
