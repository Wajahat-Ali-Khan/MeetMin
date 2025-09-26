import uvicorn
from fastapi import FastAPI
from .routers import auth_router, transcripts_router
from .db import init_db
from .config import settings

app = FastAPI(title="Meeting Minutes Summarizer & Action Extractor")

# include routers
app.include_router(auth_router.router)
app.include_router(transcripts_router.router)

@app.on_event("startup")
async def startup_event():
    # initialize DB (creates tables if missing)
    await init_db()
    # Optionally: create a demo user for quick testing
    from .db import AsyncSessionLocal
    from .services.repo import get_user_by_username, create_user
    from .auth import get_password_hash
    async with AsyncSessionLocal() as db:
        u = await get_user_by_username(db, "demo")
        if not u:
            hashed = get_password_hash("demo")
            await create_user(db, "demo", hashed)

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
