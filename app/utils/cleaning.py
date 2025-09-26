import re
from typing import List, Tuple

def basic_clean_text(raw: str) -> str:
    """
    Basic cleaning:
    - Normalize whitespace
    - Remove timestamps like [00:01:23]
    - Strip repeated speaker markers if noisy
    """
    text = raw
    # remove common timestamp patterns
    text = re.sub(r"\[\d{1,2}:\d{2}(:\d{2})?\]", " ", text)
    text = re.sub(r"\d{1,2}:\d{2}(?::\d{2})?", " ", text)
    # collapse multiple spaces and newlines
    text = re.sub(r"\s+", " ", text).strip()
    return text

def chunk_text(text: str, max_chars: int = 2000) -> List[str]:
    """
    Simple chunker that returns list of text chunks <= max_chars.
    """
    if len(text) <= max_chars:
        return [text]
    chunks = []
    start = 0
    while start < len(text):
        end = start + max_chars
        # try to break at sentence boundary
        piece = text[start:end]
        if end < len(text):
            # extend to next period if possible
            next_period = text.find('.', end)
            if next_period != -1 and next_period - start <= max_chars + 200:
                end = next_period + 1
                piece = text[start:end]
        chunks.append(piece.strip())
        start = end
    return chunks
