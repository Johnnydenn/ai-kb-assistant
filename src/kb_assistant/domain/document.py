"""Pure domain model for knowledge documents."""

from __future__ import annotations

import re
from dataclasses import dataclass

MAX_TITLE_LENGTH = 200
MAX_CONTENT_LENGTH = 100_000
MAX_SOURCE_LENGTH = 100

_HORIZONTAL_WHITESPACE = re.compile(r"[ \t\u00a0]+")
_EXCESS_NEWLINES = re.compile(r"\n{3,}")


class DocumentValidationError(ValueError):
    """Raised when a document field violates a domain constraint."""

    def __init__(self, code: str, message: str) -> None:
        """Create an error carrying a machine-readable ``code``."""
        super().__init__(message)
        self.code = code


def normalize_text(text: str) -> str:
    """Collapse redundant whitespace and strip the result.

    Runs of spaces, tabs and non-breaking spaces become one space, three or more
    consecutive newlines become exactly two, and surrounding whitespace is removed.
    The function is idempotent: applying it twice yields the same text.
    """
    collapsed = _HORIZONTAL_WHITESPACE.sub(" ", text)
    collapsed = _EXCESS_NEWLINES.sub("\n\n", collapsed)
    return collapsed.strip()


@dataclass(frozen=True, slots=True)
class KnowledgeDocument:
    """A validated knowledge-base document with normalized text fields."""

    document_id: str
    title: str
    content: str
    source: str

    @classmethod
    def create(
        cls,
        document_id: str,
        title: str,
        content: str,
        source: str,
    ) -> KnowledgeDocument:
        """Normalize, validate and build a document.

        Raises:
            DocumentValidationError: If a field is empty or exceeds its limit.
        """
        normalized_title = normalize_text(title)
        normalized_content = normalize_text(content)
        normalized_source = normalize_text(source)

        _validate_text(normalized_title, MAX_TITLE_LENGTH, "title")
        _validate_text(normalized_content, MAX_CONTENT_LENGTH, "content")
        _validate_text(normalized_source, MAX_SOURCE_LENGTH, "source")

        return cls(
            document_id=document_id,
            title=normalized_title,
            content=normalized_content,
            source=normalized_source,
        )


def _validate_text(value: str, max_length: int, field: str) -> None:
    """Validate one normalized text field, raising a coded error on failure."""
    if not value:
        raise DocumentValidationError(f"{field}_empty", f"{field.capitalize()} must not be empty.")
    if len(value) > max_length:
        raise DocumentValidationError(
            f"{field}_too_long",
            f"{field.capitalize()} must be at most {max_length} characters.",
        )
