"""
Text chunking using a recursive character-based splitter with tiktoken counting.
"""
import tiktoken

from state import CHUNK_SIZE, CHUNK_OVERLAP

_enc: tiktoken.Encoding | None = None


def _get_encoder() -> tiktoken.Encoding:
    global _enc
    if _enc is None:
        _enc = tiktoken.get_encoding("cl100k_base")
    return _enc


def _token_len(text: str) -> int:
    return len(_get_encoder().encode(text))


def chunk_text(
    text: str,
    filename: str,
    page_number: int,
    session_id: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[dict]:
    """
    Recursively split text into token-bounded chunks.
    Returns list of dicts with keys: text, filename, page_number, session_id, chunk_index.
    """
    separators = ["\n\n", "\n", ". ", " ", ""]
    raw_chunks = _recursive_split(text, separators, chunk_size, overlap)

    result = []
    for i, chunk_text_str in enumerate(raw_chunks):
        result.append(
            {
                "text": chunk_text_str,
                "filename": filename,
                "page_number": page_number,
                "session_id": session_id,
                "chunk_index": i,
            }
        )
    return result


def _recursive_split(
    text: str,
    separators: list[str],
    chunk_size: int,
    overlap: int,
) -> list[str]:
    """Split text recursively, trying each separator in order."""
    if _token_len(text) <= chunk_size:
        return [text] if text.strip() else []

    sep = ""
    remaining_seps = []
    for i, s in enumerate(separators):
        if s in text:
            sep = s
            remaining_seps = separators[i + 1 :]
            break

    if not sep and not remaining_seps:
        # Fall back to hard token split
        return _hard_token_split(text, chunk_size, overlap)

    parts = text.split(sep)
    chunks: list[str] = []
    current_parts: list[str] = []
    current_len = 0

    for part in parts:
        part_len = _token_len(part + sep)
        if current_len + part_len > chunk_size and current_parts:
            merged = sep.join(current_parts).strip()
            if _token_len(merged) > chunk_size:
                # Try next separator on this merged piece
                chunks.extend(_recursive_split(merged, remaining_seps, chunk_size, overlap))
            elif merged:
                chunks.append(merged)
            # Overlap: retain trailing parts that fit within overlap tokens
            overlap_parts: list[str] = []
            overlap_len = 0
            for p in reversed(current_parts):
                p_len = _token_len(p + sep)
                if overlap_len + p_len <= overlap:
                    overlap_parts.insert(0, p)
                    overlap_len += p_len
                else:
                    break
            current_parts = overlap_parts
            current_len = overlap_len

        current_parts.append(part)
        current_len += part_len

    if current_parts:
        merged = sep.join(current_parts).strip()
        if merged:
            if _token_len(merged) > chunk_size:
                chunks.extend(_recursive_split(merged, remaining_seps, chunk_size, overlap))
            else:
                chunks.append(merged)

    return chunks


def _hard_token_split(text: str, chunk_size: int, overlap: int) -> list[str]:
    enc = _get_encoder()
    tokens = enc.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = min(start + chunk_size, len(tokens))
        chunk = enc.decode(tokens[start:end])
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks
