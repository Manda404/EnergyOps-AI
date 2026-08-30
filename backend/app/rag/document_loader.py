"""Document extraction and recursive chunking utilities for EnergyOps-AI RAG."""

from pathlib import Path

import pymupdf

RECURSIVE_SEPARATORS = ["\n\n", "\n", ". ", "; ", ": ", " ", ""]


def extract_text_by_page(path: Path) -> list[tuple[int, str]]:
    """Extract text by page from a PDF or as a single page from a text file."""
    if path.suffix.lower() == ".pdf":
        doc = pymupdf.open(path)
        return [(page.number + 1, page.get_text("text")) for page in doc]
    return [(1, path.read_text(encoding="utf-8"))]


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 120) -> list[str]:
    """Split text with recursive separators and merge chunks with overlap."""
    clean = "\n".join(line.strip() for line in text.splitlines() if line.strip())
    if not clean:
        return []
    splits = _recursive_split(clean, chunk_size, RECURSIVE_SEPARATORS)
    return _merge_splits(splits, chunk_size, overlap)


def _recursive_split(text: str, chunk_size: int, separators: list[str]) -> list[str]:
    """Recursively split text using the best available separator."""
    if len(text) <= chunk_size:
        return [text]
    separator = separators[-1]
    remaining = separators[-1:]
    for index, candidate in enumerate(separators):
        if candidate == "" or candidate in text:
            separator = candidate
            remaining = separators[index + 1 :]
            break

    if separator:
        raw_splits = text.split(separator)
        splits = [
            split + separator if position < len(raw_splits) - 1 else split
            for position, split in enumerate(raw_splits)
            if split
        ]
    else:
        splits = [text[index : index + chunk_size] for index in range(0, len(text), chunk_size)]

    chunks: list[str] = []
    for split in splits:
        if len(split) <= chunk_size:
            chunks.append(split)
        elif remaining:
            chunks.extend(_recursive_split(split, chunk_size, remaining))
        else:
            chunks.extend(
                split[index : index + chunk_size]
                for index in range(0, len(split), chunk_size)
            )
    return chunks


def _merge_splits(splits: list[str], chunk_size: int, overlap: int) -> list[str]:
    """Merge recursive splits into bounded chunks while preserving overlap."""
    chunks: list[str] = []
    current = ""
    for split in splits:
        if len(current) + len(split) <= chunk_size:
            current += split
            continue
        if current.strip():
            chunks.append(current.strip())
        current = (current[-overlap:] if overlap > 0 else "") + split
        while len(current) > chunk_size:
            chunks.append(current[:chunk_size].strip())
            current = (current[chunk_size - overlap :] if overlap > 0 else current[chunk_size:])
    if current.strip():
        chunks.append(current.strip())
    return chunks
