import pytest


@pytest.mark.asyncio
async def test_register_success(client, sample_user):
    resp = await client.post("/api/auth/register", json=sample_user)
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["username"] == sample_user["username"]
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client, sample_user):
    await client.post("/api/auth/register", json=sample_user)
    resp = await client.post("/api/auth/register", json=sample_user)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_register_short_password(client):
    resp = await client.post("/api/auth/register", json={
        "username": "u", "email": "a@b.com", "password": "123"
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_register_invalid_email(client):
    resp = await client.post("/api/auth/register", json={
        "username": "u", "email": "not-an-email", "password": "password123"
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client, sample_user):
    await client.post("/api/auth/register", json=sample_user)
    resp = await client.post("/api/auth/login", json={
        "email": sample_user["email"], "password": sample_user["password"]
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client, sample_user):
    await client.post("/api/auth/register", json=sample_user)
    resp = await client.post("/api/auth/login", json={
        "email": sample_user["email"], "password": "wrongpass"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_login_nonexistent_user(client):
    resp = await client.post("/api/auth/login", json={
        "email": "nobody@example.com", "password": "anything"
    })
    assert resp.status_code == 401
