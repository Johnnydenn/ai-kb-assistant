"""Persistence ports for the domain layer."""

from typing import Protocol, runtime_checkable

from kb_assistant.domain.document import KnowledgeDocument


@runtime_checkable
class DocumentRepository(Protocol):
    """Storage contract for knowledge documents keyed by id and fingerprint."""

    def save(self, document: KnowledgeDocument, fingerprint: str) -> None:
        """Persist a document together with its content fingerprint."""
        ...

    def get(self, document_id: str) -> KnowledgeDocument | None:
        """Return the document with the given id, if any."""
        ...

    def find_by_fingerprint(self, fingerprint: str) -> KnowledgeDocument | None:
        """Return the document stored under the given fingerprint, if any."""
        ...
