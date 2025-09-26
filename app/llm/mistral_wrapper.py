# app/llm/mistral_wrapper.py
"""
Hugging Face Inference wrapper (async).
Uses the Hugging Face Inference API via HTTP (async httpx).
If HUGGINGFACE_API_TOKEN not set, falls back to a minimal local mock.

Environment variables used:
- HUGGINGFACE_API_TOKEN
- HUGGINGFACE_MODEL (e.g. "mistralai/Mistral-7B-Instruct-v0.3")
- HUGGINGFACE_API_URL (default: https://api-inference.huggingface.co/models)
"""

import os
import asyncio
import httpx
from typing import Optional

HF_TOKEN = os.getenv("HUGGINGFACE_API_TOKEN")
HF_MODEL = os.getenv("HUGGINGFACE_MODEL", "mistralai/Mistral-7B-Instruct-v0.3")
HF_API_URL = os.getenv("HUGGINGFACE_API_URL", "https://api-inference.huggingface.co/models")

# Timeout and retry tuned for LLM calls
_DEFAULT_TIMEOUT = httpx.Timeout(60.0, connect=20.0)
_MAX_RETRIES = 2

# --- Mock fallback for local testing when token is not provided ---
class _MockClient:
    async def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
        # deterministic placeholder
        await asyncio.sleep(0.05)
        if "SUMMARIZE TRANSCRIPT" in prompt:
            return "Mock summary: topics A, B. Decisions made: D. Next steps: X."
        if "EXTRACT ACTION ITEMS" in prompt:
            return "- [Action] Do X; Assignee: Alice; Deadline: 2025-10-01"
        if "VALIDATE ACTION ITEMS" in prompt:
            return "Validation: OK"
        if "QUESTION:" in prompt or "QUESTION" in prompt:
            return "Mock answer based on transcript context."
        return "Info not found"

_mock_client = _MockClient()

# --- Real HF client implementation ---
async def _call_hf_inference(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
    """
    Calls HF Inference API endpoint:
      POST https://api-inference.huggingface.co/models/{model}
    Body:
      {"inputs": prompt, "parameters": {...}}
    Returns the text output (concatenated if list).
    """
    if not HF_TOKEN:
        # no token: fallback to mock
        return await _mock_client.generate(prompt, max_tokens=max_tokens, temperature=temperature)

    url = f"{HF_API_URL}/{HF_MODEL}"
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    payload = {
        "inputs": prompt,
        "parameters": {
            "max_new_tokens": max_tokens,
            "temperature": float(temperature),
            # Add other generation parameters as needed
            "return_full_text": False,
        },
        "options": {
            "use_cache": True,
            "wait_for_model": True
        }
    }

    # simple retry loop for transient errors
    last_exc: Optional[Exception] = None
    for attempt in range(_MAX_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=_DEFAULT_TIMEOUT) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                # HF Inference API sometimes returns dict with "generated_text" or a list
                # Handle common shapes:
                if isinstance(data, dict):
                    # e.g., {"generated_text": "..."}
                    if "generated_text" in data:
                        return data["generated_text"]
                    # some models return {'error': ...}
                    if "error" in data:
                        raise RuntimeError(f"HF Inference error: {data['error']}")
                if isinstance(data, list):
                    # e.g., [{"generated_text": "..."}]
                    texts = []
                    for item in data:
                        if isinstance(item, dict) and "generated_text" in item:
                            texts.append(item["generated_text"])
                        elif isinstance(item, str):
                            texts.append(item)
                    return "\n".join(texts).strip()
                # fallback: try to coerce to string
                return str(data)
        except Exception as exc:
            last_exc = exc
            # only retry for transient HTTP issues
            if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code in (429, 502, 503, 504):
                await asyncio.sleep(1 + attempt * 2)
                continue
            # otherwise re-raise after logging
            raise
    # if we exit retry loop with failure:
    raise last_exc or RuntimeError("Unknown HF inference error")

# Public async generate function used by agent
async def generate(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
    """
    Wrapper used everywhere in the app. Returns the generated text.
    """
    return await _call_hf_inference(prompt, max_tokens=max_tokens, temperature=temperature)

















# import asyncio
# from typing import List

# # MOCKED LLM wrapper.
# # Replace this with real Mistral / Ollama / HuggingFace client.
# # This wrapper exposes async `generate` and `generate_batch` methods.

# class MockMistralClient:
#     def __init__(self, api_key: str | None = None):
#         self.api_key = api_key

#     async def generate(self, prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
#         # crude, deterministic placeholder based on prompt markers
#         await asyncio.sleep(0.1)  # simulate network latency
#         if "SUMMARIZE TRANSCRIPT" in prompt:
#             return "This is a concise summary of the meeting: main topics discussed: A, B, C. Decisions: D. Next steps: E."
#         if "EXTRACT ACTION ITEMS" in prompt:
#             return (
#                 "- [Action] Implement feature X; Assignee: Alice; Deadline: 2025-10-01\n"
#                 "- [Action] Prepare sales deck; Assignee: Bob; Deadline: 2025-09-30"
#             )
#         if "VALIDATE ACTION ITEMS" in prompt:
#             return "Validation: All extracted items have assignees. Deadlines normalized where possible."
#         if "QUESTION:" in prompt:
#             return "Answer derived from transcript context: key point is X."
#         # default
#         return "Info not found"

# # Singleton client
# _client = MockMistralClient()

# async def generate(prompt: str, max_tokens: int = 512, temperature: float = 0.0) -> str:
#     return await _client.generate(prompt, max_tokens=max_tokens, temperature=temperature)
