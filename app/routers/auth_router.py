from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import AsyncSessionLocal
from ..services.repo import create_user, get_user_by_username
from ..auth import authenticate_user, create_access_token, get_password_hash

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/token")
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    async with AsyncSessionLocal() as db:
        user = await authenticate_user(db, form_data.username, form_data.password)
        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
        access_token = create_access_token({"sub": user.username})
        return {"access_token": access_token, "token_type": "bearer"}

@router.post("/register", status_code=201)
async def register_user(username: str, password: str):
    async with AsyncSessionLocal() as db:
        existing = await get_user_by_username(db, username)
        if existing:
            raise HTTPException(status_code=400, detail="Username already registered")
        hashed = get_password_hash(password)
        user = await create_user(db, username, hashed)
        return {"id": user.id, "username": user.username}
