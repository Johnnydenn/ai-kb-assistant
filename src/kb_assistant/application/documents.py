"""Application use cases for knowledge documents."""

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from uuid import uuid4

from kb_assistant.domain.document import KnowledgeDocument
from kb_assistant.domain.ports import DocumentRepository


@dataclass(frozen=True, slots=True)
class IngestResult:
    """Outcome of an ingest request."""

    document_id: str
    status: str


def _default_id_factory() -> str:
    """Return a fresh random document id."""
    return uuid4().hex


def _fingerprint(document: KnowledgeDocument) -> str:
    """Return a SHA-256 fingerprint over the normalized text fields."""
    payload = json.dumps(
        [document.title, document.content, document.source],
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class DocumentService:
    """Use cases for ingesting and retrieving knowledge documents."""

    def __init__(
        self,
        repository: DocumentRepository,
        id_factory: Callable[[], str] | None = None,
    ) -> None:
        """Bind the service to a repository and an optional id generator."""
        self._repository = repository
        self._id_factory = id_factory or _default_id_factory

    def ingest(self, title: str, content: str, source: str) -> IngestResult:
        """Normalize, deduplicate and store a document.

        Raises:
            DocumentValidationError: If the input fields are invalid.
        """
        candidate = KnowledgeDocument.create(
            document_id="",
            title=title,
            content=content,
            source=source,
        )
        fingerprint = _fingerprint(candidate)
        existing = self._repository.find_by_fingerprint(fingerprint)
        if existing is not None:
            return IngestResult(document_id=existing.document_id, status="duplicate")

        document = KnowledgeDocument(
            document_id=self._id_factory(),
            title=candidate.title,
            content=candidate.content,
            source=candidate.source,
        )
        self._repository.save(document, fingerprint)
        return IngestResult(document_id=document.document_id, status="stored")

    def get(self, document_id: str) -> KnowledgeDocument | None:
        """Return a stored document by id."""
        return self._repository.get(document_id)
