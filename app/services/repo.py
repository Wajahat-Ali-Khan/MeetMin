from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from ..models import User, Transcript, Summary, ActionItem
from typing import List

# Database repository helpers

async def create_user(db: AsyncSession, username: str, hashed_password: str) -> User:
    user = User(username=username, hashed_password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user

async def get_user_by_username(db: AsyncSession, username: str):
    q = await db.execute(select(User).where(User.username == username))
    return q.scalars().first()

async def create_transcript(db: AsyncSession, owner_id: int, title: str | None, raw_text: str, metadata: dict | None):
    t = Transcript(owner_id=owner_id, title=title, raw_text=raw_text, metadata=metadata)
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return t

async def get_transcript(db: AsyncSession, transcript_id: int):
    q = await db.execute(select(Transcript).where(Transcript.id == transcript_id))
    return q.scalars().first()

async def save_summary(db: AsyncSession, transcript_id: int, summary_text: str):
    # Upsert-like behavior: create or update
    existing = await db.execute(select(Summary).where(Summary.transcript_id == transcript_id))
    existing = existing.scalars().first()
    if existing:
        existing.summary_text = summary_text
        await db.commit()
        await db.refresh(existing)
        return existing
    s = Summary(transcript_id=transcript_id, summary_text=summary_text)
    db.add(s)
    await db.commit()
    await db.refresh(s)
    return s

async def save_action_items(db: AsyncSession, transcript_id: int, items: List[dict]):
    # Delete existing items for simplicity, then insert new ones
    # (Production: consider upsert based on stable IDs)
    existing = await db.execute(select(ActionItem).where(ActionItem.transcript_id == transcript_id))
    existing_items = existing.scalars().all()
    for it in existing_items:
        await db.delete(it)
    await db.commit()
    created = []
    for i in items:
        ai = ActionItem(
            transcript_id=transcript_id,
            description=i.get("description", ""),
            assignee=i.get("assignee"),
            deadline=i.get("deadline")
        )
        db.add(ai)
        created.append(ai)
    await db.commit()
    for c in created:
        await db.refresh(c)
    return created
