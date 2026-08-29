from backend.app.core.settings import get_settings
from backend.app.rag.vector_store import LocalVectorStore


def main() -> None:
    settings = get_settings()
    store = LocalVectorStore(settings.vector_metadata_path)
    for path in settings.sample_docs_path.glob("*"):
        if path.suffix.lower() in {".txt", ".pdf"}:
            store.add_file(path)
            print(f"Indexed {path}")


if __name__ == "__main__":
    main()

