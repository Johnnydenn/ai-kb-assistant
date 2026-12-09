"""In-memory storage adapters."""

from kb_assistant.domain.document import KnowledgeDocument


class InMemoryDocumentRepository:
    """Process-local document storage implementing the repository port."""

    def __init__(self) -> None:
        """Create empty id and fingerprint indexes."""
        self._by_id: dict[str, KnowledgeDocument] = {}
        self._by_fingerprint: dict[str, KnowledgeDocument] = {}

    def save(self, document: KnowledgeDocument, fingerprint: str) -> None:
        """Store a document under its id and fingerprint, overwriting on conflict."""
        self._by_id[document.document_id] = document
        self._by_fingerprint[fingerprint] = document

    def get(self, document_id: str) -> KnowledgeDocument | None:
        """Return the document stored under the given id, if any."""
        return self._by_id.get(document_id)

    def find_by_fingerprint(self, fingerprint: str) -> KnowledgeDocument | None:
        """Return the document stored under the given fingerprint, if any."""
        return self._by_fingerprint.get(fingerprint)
