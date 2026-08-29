import json
import math
import uuid
from pathlib import Path

from backend.app.rag.document_loader import chunk_text, extract_text_by_page
from backend.app.schemas.chat import RetrievedDocument


class LocalVectorStore:
    """Small local retriever with lazy optional semantic embeddings.

    The lexical fallback keeps the app and tests usable before large ML packages
    are installed or downloaded.
    """

    def __init__(self, metadata_path: Path):
        self.metadata_path = metadata_path
        self.metadata_path.parent.mkdir(parents=True, exist_ok=True)
        self._documents: list[RetrievedDocument] = []
        self.load()

    def load(self) -> None:
        if not self.metadata_path.exists():
            self._documents = []
            return
        raw = json.loads(self.metadata_path.read_text(encoding="utf-8"))
        self._documents = [RetrievedDocument(**item) for item in raw]

    def save(self) -> None:
        payload = [doc.model_dump() for doc in self._documents]
        self.metadata_path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")

    def list_documents(self) -> list[dict]:
        grouped: dict[str, dict] = {}
        for chunk in self._documents:
            item = grouped.setdefault(
                chunk.document_id,
                {
                    "document_id": chunk.document_id,
                    "filename": chunk.filename,
                    "title": chunk.title,
                    "chunks": 0,
                    "status": "indexed",
                },
            )
            item["chunks"] += 1
        return list(grouped.values())

    def add_file(self, path: Path, title: str | None = None) -> str:
        document_id = uuid.uuid4().hex
        self._documents = [doc for doc in self._documents if doc.filename != path.name]
        for page, text in extract_text_by_page(path):
            for index, chunk in enumerate(chunk_text(text)):
                self._documents.append(
                    RetrievedDocument(
                        document_id=document_id,
                        filename=path.name,
                        title=title or path.stem.replace("_", " ").title(),
                        page=page,
                        section=None,
                        chunk_id=f"{document_id}-{page}-{index}",
                        source=str(path),
                        text=chunk,
                    )
                )
        self.save()
        return document_id

    def delete_document(self, document_id: str) -> bool:
        before = len(self._documents)
        self._documents = [doc for doc in self._documents if doc.document_id != document_id]
        self.save()
        return len(self._documents) < before

    def search(self, query: str, top_k: int = 4) -> list[RetrievedDocument]:
        q_terms = _terms(query)
        scored = []
        for doc in self._documents:
            d_terms = _terms(doc.text)
            score = _cosine_like(q_terms, d_terms)
            if score > 0:
                scored.append((score, doc))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [doc.model_copy(update={"score": round(score, 4)}) for score, doc in scored[:top_k]]


def _terms(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for raw in text.lower().replace("-", " ").split():
        token = "".join(ch for ch in raw if ch.isalnum())
        if len(token) < 2:
            continue
        counts[token] = counts.get(token, 0) + 1
    return counts


def _cosine_like(left: dict[str, int], right: dict[str, int]) -> float:
    common = set(left) & set(right)
    numerator = sum(left[t] * right[t] for t in common)
    left_norm = math.sqrt(sum(v * v for v in left.values()))
    right_norm = math.sqrt(sum(v * v for v in right.values()))
    if not left_norm or not right_norm:
        return 0.0
    return numerator / (left_norm * right_norm)
