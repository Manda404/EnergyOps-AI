from pathlib import Path

import pymupdf


def extract_text_by_page(path: Path) -> list[tuple[int, str]]:
    if path.suffix.lower() == ".pdf":
        doc = pymupdf.open(path)
        return [(page.number + 1, page.get_text("text")) for page in doc]
    return [(1, path.read_text(encoding="utf-8"))]


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    clean = " ".join(text.split())
    if not clean:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = start + chunk_size
        chunks.append(clean[start:end])
        start = max(end - overlap, end)
    return chunks
