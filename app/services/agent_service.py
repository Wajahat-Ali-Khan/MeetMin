from ..llm.mistral_wrapper import generate
from ..utils.cleaning import basic_clean_text, chunk_text
from ..utils.prompts import SUMMARIZE_PROMPT, EXTRACT_ACTIONS_PROMPT, VALIDATE_ACTIONS_PROMPT, ASK_PROMPT
from sqlalchemy.ext.asyncio import AsyncSession
from ..services.repo import save_summary, save_action_items, get_transcript
import re
from typing import List, Dict

async def run_agent_pipeline(db: AsyncSession, transcript_id: int) -> Dict:
    """
    Multi-step pipeline:
    1. Load transcript
    2. Clean & preprocess
    3. Summarize (possibly chunked)
    4. Extract action items
    5. Validate action items
    6. Persist results
    """
    t = await get_transcript(db, transcript_id)
    if not t:
        raise ValueError("Transcript not found")
    raw = t.raw_text
    cleaned = basic_clean_text(raw)

    # Summarization: chunk if long, summarize each chunk and combine (simple approach)
    chunks = chunk_text(cleaned, max_chars=2000)
    summaries = []
    for c in chunks:
        prompt = SUMMARIZE_PROMPT.format(transcript=c)
        summary = await generate(prompt, max_tokens=400, temperature=0.0)
        summaries.append(summary.strip())
    combined_summary = "\n\n".join(summaries)

    # Action extraction using combined cleaned text
    extract_prompt = EXTRACT_ACTIONS_PROMPT.format(transcript=cleaned)
    raw_actions = await generate(extract_prompt, max_tokens=300, temperature=0.0)
    # Normalize raw_actions into list of dicts
    parsed_items = parse_markdown_actions(raw_actions)

    # Validate actions
    validate_prompt = VALIDATE_ACTIONS_PROMPT.format(actions=raw_actions)
    validated_raw = await generate(validate_prompt, max_tokens=200, temperature=0.0)
    validated_items = parse_markdown_actions(validated_raw)

    # persist
    summary_obj = await save_summary(db, transcript_id, combined_summary)
    # Save validated items (if empty, fallback to parsed_items)
    final_items = validated_items if validated_items else parsed_items
    saved_actions = await save_action_items(db, transcript_id, final_items)

    return {
        "summary": summary_obj.summary_text,
        "action_items": [ {"id": a.id, "description": a.description, "assignee": a.assignee, "deadline": a.deadline} for a in saved_actions ]
    }

def parse_markdown_actions(md: str) -> List[Dict]:
    """
    Parse lines like:
    - [Action] Implement feature X; Assignee: Alice; Deadline: 2025-10-01
    """
    lines = [l.strip() for l in md.splitlines() if l.strip().startswith("-")]
    items = []
    for line in lines:
        # remove leading "- [Action]" if present
        line = re.sub(r"^-+\s*(?:\[Action\])?\s*", "", line, flags=re.I)
        # split by ; into parts
        parts = [p.strip() for p in line.split(";") if p.strip()]
        description = parts[0] if parts else ""
        assignee = None
        deadline = None
        for p in parts[1:]:
            if p.lower().startswith("assignee:"):
                assignee = p.split(":",1)[1].strip()
            if p.lower().startswith("deadline:"):
                deadline = p.split(":",1)[1].strip()
        items.append({"description": description, "assignee": assignee or "Unassigned", "deadline": deadline or "TBD"})
    return items

async def ask_question_about_transcript(db: AsyncSession, transcript_id: int, question: str) -> str:
    t = await get_transcript(db, transcript_id)
    if not t:
        return "Info not found"
    cleaned = basic_clean_text(t.raw_text)
    # create context: chunk and pick first few chunks
    chunks = chunk_text(cleaned, max_chars=1500)
    context = "\n\n".join(chunks[:3])
    prompt = ASK_PROMPT.format(question=question, context=context)
    ans = await generate(prompt, max_tokens=300, temperature=0.0)
    return ans.strip()
