import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock, patch
import fakeredis.aioredis as fakeredis
import uuid

# ── Patch DB before importing app ────────────────────────────────────────────

@pytest.fixture(autouse=True)
def patch_db(monkeypatch):
    """Replace motor + redis with in-memory fakes for all tests."""
    import app.core.database as db_module

    # Fake MongoDB using a plain dict store
    class FakeCollection:
        def __init__(self):
            self._store: dict = {}

        async def find_one(self, query):
            for doc in self._store.values():
                match = all(doc.get(k) == v for k, v in query.items())
                if match:
                    return doc
            return None

        async def insert_one(self, doc):
            self._store[doc["_id"]] = doc

        async def delete_one(self, query):
            for key in list(self._store.keys()):
                doc = self._store[key]
                if all(doc.get(k) == v for k, v in query.items()):
                    del self._store[key]
                    return

        def find(self, query):
            results = [doc for doc in self._store.values()
                       if all(doc.get(k) == v for k, v in query.items())]
            class AsyncList:
                async def to_list(self_, n): return results
            return AsyncList()

    class FakeDB:
        def __init__(self):
            self.users = FakeCollection()
            self.documents = FakeCollection()

    fake_db = FakeDB()
    fake_redis = fakeredis.FakeRedis(decode_responses=True)

    monkeypatch.setattr(db_module, "_mongo_client", MagicMock())
    monkeypatch.setattr(db_module, "_redis_client", fake_redis)
    monkeypatch.setattr(db_module, "get_db", lambda: fake_db)
    monkeypatch.setattr(db_module, "get_redis", lambda: fake_redis)

    return fake_db


@pytest_asyncio.fixture
async def client(patch_db):
    from app.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_user():
    return {"username": "testuser", "email": "test@example.com", "password": "secret123"}


@pytest.fixture
def sample_doc_id():
    return str(uuid.uuid4())
