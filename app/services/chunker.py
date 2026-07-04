import re


def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than chunk_overlap")

    sentences = re.split(r"(?<=[.!?])\s+", normalized)
    chunks: list[str] = []
    current = ""

    for sentence in sentences:
        if len(sentence) > chunk_size:
            chunks.extend(_split_long_text(sentence, chunk_size, overlap))
            current = ""
            continue

        candidate = f"{current} {sentence}".strip()
        if len(candidate) <= chunk_size:
            current = candidate
        else:
            if current:
                chunks.append(current)
            current = _with_overlap(chunks[-1] if chunks else "", sentence, overlap)

    if current:
        chunks.append(current)

    return [chunk for chunk in chunks if chunk.strip()]


def _split_long_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end].strip())
        if end == len(text):
            break
        start = max(0, end - overlap)
    return chunks


def _with_overlap(previous: str, next_text: str, overlap: int) -> str:
    if not previous or overlap <= 0:
        return next_text
    prefix = previous[-overlap:].strip()
    return f"{prefix} {next_text}".strip()

