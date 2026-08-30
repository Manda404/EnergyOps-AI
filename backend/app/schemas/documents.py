"""Pydantic schemas for indexed document metadata."""

from pydantic import BaseModel


class DocumentInfo(BaseModel):
    """Metadata returned for an uploaded or indexed document."""

    document_id: str
    filename: str
    title: str | None = None
    chunks: int
    status: str
