import uuid
from datetime import datetime
from fastapi import HTTPException, status
from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token
from app.models.schemas import UserRegister, UserLogin, TokenResponse


async def register_user(data: UserRegister) -> TokenResponse:
    db = get_db()
    existing = await db.users.find_one({"email": data.email})
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    user_id = str(uuid.uuid4())
    await db.users.insert_one({
        "_id": user_id,
        "username": data.username,
        "email": data.email,
        "hashed_password": hash_password(data.password),
        "created_at": datetime.utcnow(),
    })
    token = create_access_token({"sub": user_id})
    return TokenResponse(access_token=token, username=data.username)


async def login_user(data: UserLogin) -> TokenResponse:
    db = get_db()
    user = await db.users.find_one({"email": data.email})
    if not user or not verify_password(data.password, user["hashed_password"]):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    token = create_access_token({"sub": user["_id"]})
    return TokenResponse(access_token=token, username=user["username"])
