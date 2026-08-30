import numpy as np

from backend.app.rag.document_loader import chunk_text
from backend.app.rag.vector_store import HybridRAGRetriever


def test_recursive_chunking_prefers_section_boundaries():
    text = "Section A.\n\n" + ("alpha " * 40) + "\n\nSection B.\n\n" + ("beta " * 40)

    chunks = chunk_text(text, chunk_size=120, overlap=20)

    assert len(chunks) > 1
    assert chunks[0].startswith("Section A.")
    assert any(chunk.startswith("Section B.") or "Section B." in chunk for chunk in chunks)
    assert all(len(chunk) <= 120 for chunk in chunks)


def test_vector_store_indexes_and_retrieves_text(tmp_path):
    doc = tmp_path / "manual.txt"
    doc.write_text("RC-51 means insufficient funds or issuer refusal.", encoding="utf-8")
    store = HybridRAGRetriever(tmp_path / "metadata.json", search_mode="sparse")
    store.add_file(doc)

    results = store.search("Que signifie RC-51 ?")

    assert results
    assert results[0].filename == "manual.txt"


class FakeHybridStore(HybridRAGRetriever):
    def _embed_texts(self, texts: list[str]) -> np.ndarray | None:
        vectors = []
        for text in texts:
            lowered = text.lower()
            if "insufficient funds" in lowered or "card rejected" in lowered:
                vectors.append([1.0, 0.0])
            else:
                vectors.append([0.0, 1.0])
        return np.asarray(vectors, dtype=float)


def test_vector_store_combines_sparse_and_dense_search(tmp_path):
    payment_doc = tmp_path / "payment.txt"
    payment_doc.write_text("RC-51 means insufficient funds or issuer refusal.", encoding="utf-8")
    connectivity_doc = tmp_path / "connectivity.txt"
    connectivity_doc.write_text(
        "Heartbeat missed for 15 minutes means site connectivity risk.",
        encoding="utf-8",
    )
    store = FakeHybridStore(tmp_path / "metadata.json", search_mode="hybrid")
    store.add_file(payment_doc)
    store.add_file(connectivity_doc)

    results = store.search("Why was the customer card rejected?")

    assert results
    assert results[0].filename == "payment.txt"
