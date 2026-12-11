"""Regression tests pinning counterexamples reported by the property tests."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from kb_assistant.app import create_app
from kb_assistant.domain.document import normalize_text

_NO_BREAK_SPACE = chr(0x00A0)
_LONE_SURROGATE = chr(0xD800)


def _client() -> TestClient:
    """Build a client over a fresh application instance for test isolation."""
    return TestClient(create_app())


def _payload() -> dict[str, str]:
    """Return a valid create-document payload, overridable per test."""
    return {
        "title": "Vacation policy",
        "content": "Employees receive 25 paid vacation days per year.",
        "source": "handbook/hr",
    }


def _post_raw(client: TestClient, payload: dict[str, str]) -> httpx.Response:
    """POST a payload with ASCII escapes so a lone surrogate reaches the server."""
    body = json.dumps(payload, ensure_ascii=True).encode("ascii")
    return client.post("/documents", content=body, headers={"Content-Type": "application/json"})


def test_crlf_blank_line_run_is_collapsed() -> None:
    """Regression: CRLF blank lines bypassed the newline-only collapse regex.

    The input joins ``a`` and ``b`` with four CRLF sequences. After the old
    horizontal-whitespace pass it still held four line breaks spelled as CRLF, so
    the ``\\n{3,}`` pattern never matched and the text came back unchanged.
    """
    assert normalize_text("a\r\n\r\n\r\n\r\nb") == "a\n\nb"


def test_blank_lines_with_spaces_are_collapsed() -> None:
    """Regression: spaces between newlines hid a run of blank lines.

    The input is ``a``, a newline, a space, a newline, a space, a newline, a space
    and ``b``. The old regex only matched three *consecutive* newlines, so the
    horizontal whitespace between them kept the run alive. The single space before
    ``b`` survives, because normalization collapses whitespace runs, not spacing
    around line breaks.
    """
    assert normalize_text("a\n \n \n b") == "a\n\n b"


@pytest.mark.parametrize("field", ["title", "content", "source"])
def test_lone_surrogate_is_rejected_with_validation_error(field: str) -> None:
    """Regression: a lone surrogate reached fingerprinting and crashed it.

    The raw body carries the JSON escape for one unpaired surrogate code point. The
    domain accepted the field, then the SHA-256 fingerprint failed to encode it as
    UTF-8 and the request ended as a 500. It must be a 422 with a coded error.
    """
    response = _post_raw(_client(), {**_payload(), field: _LONE_SURROGATE})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == f"{field}_invalid_unicode"


def test_get_unknown_document_returns_not_found() -> None:
    """Mentor review: an unknown document id answers 404 with detail code not_found."""
    response = _client().get("/documents/does-not-exist")

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "not_found"


def test_documents_differing_only_in_whitespace_are_duplicates() -> None:
    """Mentor review: dedup hashes normalized text, so spacing variants collide.

    ``a`` + three spaces + ``b`` and ``a`` + two non-breaking spaces + ``b``
    normalize to the same title, so the second ingest is a ``duplicate`` that
    reuses the first document id.
    """
    client = _client()
    first = client.post("/documents", json={**_payload(), "title": "a   b"})
    assert first.status_code == 201

    variant = f"a{_NO_BREAK_SPACE * 2}b"
    second = client.post("/documents", json={**_payload(), "title": variant})

    assert second.status_code == 200
    second_body = second.json()
    assert second_body["status"] == "duplicate"
    assert second_body["document_id"] == first.json()["document_id"]
