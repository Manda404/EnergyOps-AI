from pydantic import BaseModel


class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    title: str | None = None
    chunks: int
    status: str

