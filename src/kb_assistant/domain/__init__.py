"""Pure domain layer: documents, normalization and validation."""

from kb_assistant.domain.document import (
    MAX_CONTENT_LENGTH,
    MAX_SOURCE_LENGTH,
    MAX_TITLE_LENGTH,
    DocumentValidationError,
    KnowledgeDocument,
    normalize_text,
)

__all__ = [
    "MAX_CONTENT_LENGTH",
    "MAX_SOURCE_LENGTH",
    "MAX_TITLE_LENGTH",
    "DocumentValidationError",
    "KnowledgeDocument",
    "normalize_text",
]
