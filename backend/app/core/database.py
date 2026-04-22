from motor.motor_asyncio import AsyncIOMotorClient
import redis.asyncio as aioredis
from app.core.config import get_settings

settings = get_settings()

_mongo_client: AsyncIOMotorClient = None
_redis_client: aioredis.Redis = None


async def connect_mongo():
    global _mongo_client
    _mongo_client = AsyncIOMotorClient(settings.MONGODB_URL)


async def close_mongo():
    global _mongo_client
    if _mongo_client:
        _mongo_client.close()


async def connect_redis():
    global _redis_client
    _redis_client = await aioredis.from_url(settings.REDIS_URL, decode_responses=True)


async def close_redis():
    global _redis_client
    if _redis_client:
        await _redis_client.close()


def get_db():
    return _mongo_client[settings.MONGODB_DB]


def get_redis():
    return _redis_client
