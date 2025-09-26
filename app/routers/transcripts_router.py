from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from ..auth import get_current_user
from ..db import AsyncSessionLocal
from ..services.repo import create_transcript, get_transcript
from ..schemas import TranscriptCreate, TranscriptOut, AskRequest, AskResponse, SummaryOut, ActionItemOut
from ..services.agent_service import run_agent_pipeline, ask_question_about_transcript
from pydantic import BaseModel
from typing import Any

router = APIRouter(prefix="/transcripts", tags=["transcripts"])

@router.post("/upload", status_code=201)
async def upload_transcript(
    title: str | None = Form(None),
    file: UploadFile | None = File(None),
    raw_text: str | None = Form(None),
    metadata: str | None = Form(None),
    current_user = Depends(get_current_user)
):
    """
    Accept either file upload (plain text or JSON with 'text' key) or raw_text form field.
    """
    if not file and not raw_text:
        raise HTTPException(status_code=400, detail="Provide file or raw_text")

    content = None
    if file:
        data = await file.read()
        try:
            # try decode as utf-8
            content = data.decode("utf-8")
        except Exception:
            raise HTTPException(status_code=400, detail="Unable to decode uploaded file")
        # if JSON with {text:...} try to parse
        try:
            import json
            parsed = json.loads(content)
            if isinstance(parsed, dict) and "text" in parsed:
                content = parsed["text"]
        except Exception:
            pass
    else:
        content = raw_text

    async with AsyncSessionLocal() as db:
        t = await create_transcript(db, owner_id=current_user.id, title=title, raw_text=content, metadata=(metadata and {"meta": metadata}) or None)
        return {"id": t.id, "title": t.title, "created_at": t.created_at}

@router.post("/{transcript_id}/process")
async def process_transcript(transcript_id: int, current_user = Depends(get_current_user)):
    async with AsyncSessionLocal() as db:
        # ensure owner
        t = await get_transcript(db, transcript_id)
        if not t or t.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transcript not found")
        result = await run_agent_pipeline(db, transcript_id)
        return result

@router.get("/{transcript_id}")
async def get_transcript_with_outputs(transcript_id: int, current_user = Depends(get_current_user)):
    async with AsyncSessionLocal() as db:
        t = await get_transcript(db, transcript_id)
        if not t or t.owner_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        # fetch summary & actions
        summary = t.summary.summary_text if t.summary else None
        actions = [{"id": a.id, "description": a.description, "assignee": a.assignee, "deadline": a.deadline, "is_completed": a.is_completed} for a in t.action_items]
        return {"id": t.id, "title": t.title, "raw_text": t.raw_text, "metadata": t.metadata, "summary": summary, "action_items": actions}

@router.post("/ask")
async def ask_about_transcript(req: AskRequest, current_user = Depends(get_current_user)):
    async with AsyncSessionLocal() as db:
        # permission check
        t = await get_transcript(db, req.transcript_id)
        if not t or t.owner_id != current_user.id:
            raise HTTPException(status_code=404, detail="Transcript not found")
        answer = await ask_question_about_transcript(db, req.transcript_id, req.question)
        return {"answer": answer}
