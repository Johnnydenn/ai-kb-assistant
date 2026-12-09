"""HTTP endpoints for knowledge documents."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel

from kb_assistant.application.documents import DocumentService
from kb_assistant.domain.document import DocumentValidationError, KnowledgeDocument


class CreateDocumentRequest(BaseModel):
    """Request body for ingesting a knowledge document."""

    title: str
    content: str
    source: str


class DocumentResponse(BaseModel):
    """Public representation of a knowledge document."""

    document_id: str
    title: str
    content: str
    source: str
    status: str


documents_router = APIRouter(prefix="/documents", tags=["documents"])


def get_document_service(request: Request) -> DocumentService:
    """Return the document service bound to the application."""
    return request.app.state.document_service


def _to_response(document: KnowledgeDocument, status_value: str) -> DocumentResponse:
    """Build a response DTO from a domain document."""
    return DocumentResponse(
        document_id=document.document_id,
        title=document.title,
        content=document.content,
        source=document.source,
        status=status_value,
    )


@documents_router.post("", status_code=status.HTTP_201_CREATED)
def create_document(
    payload: CreateDocumentRequest,
    service: Annotated[DocumentService, Depends(get_document_service)],
    response: Response,
) -> DocumentResponse:
    """Ingest a document and report whether it was stored or deduplicated."""
    try:
        result = service.ingest(payload.title, payload.content, payload.source)
    except DocumentValidationError as exc:
        raise HTTPException(
            status_code=422,  # Stable integer across Starlette versions.
            detail={"code": exc.code, "message": str(exc)},
        ) from exc

    if result.status == "duplicate":
        response.status_code = status.HTTP_200_OK

    document = service.get(result.document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "internal_error",
                "message": "The stored document could not be retrieved.",
            },
        )
    return _to_response(document, result.status)


@documents_router.get("/{document_id}")
def read_document(
    document_id: str,
    service: Annotated[DocumentService, Depends(get_document_service)],
) -> DocumentResponse:
    """Return a stored document by id."""
    document = service.get(document_id)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "not_found",
                "message": f"Document {document_id!r} was not found.",
            },
        )
    return _to_response(document, "stored")
