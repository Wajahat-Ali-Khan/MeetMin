# Prompt templates used by agent steps
SUMMARIZE_PROMPT = """
SUMMARIZE TRANSCRIPT
Provide a concise structured summary. Include: Topics discussed, Decisions made, Key points, Open issues.
Transcript:
{transcript}
"""

EXTRACT_ACTIONS_PROMPT = """
EXTRACT ACTION ITEMS
Parse the transcript and return action items in markdown lines:
- [Action] <description>; Assignee: <name or 'Unassigned'>; Deadline: <YYYY-MM-DD or 'TBD'>
Transcript:
{transcript}
"""

VALIDATE_ACTIONS_PROMPT = """
VALIDATE ACTION ITEMS
Given the extracted action items:
{actions}

Validate that each action has an assignee and a deadline if mentioned. Normalize dates to YYYY-MM-DD when possible.
Return validated action items in the same markdown format.
"""

ASK_PROMPT = """
QUESTION:
{question}
CONTEXT:
{context}
Provide a concise answer using only the context. If not found, return "Info not found".
"""
