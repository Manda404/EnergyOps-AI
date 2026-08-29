from backend.app.rag.vector_store import LocalVectorStore


def test_vector_store_indexes_and_retrieves_text(tmp_path):
    doc = tmp_path / "manual.txt"
    doc.write_text("RC-51 means insufficient funds or issuer refusal.", encoding="utf-8")
    store = LocalVectorStore(tmp_path / "metadata.json")
    store.add_file(doc)

    results = store.search("Que signifie RC-51 ?")

    assert results
    assert results[0].filename == "manual.txt"

