"""Integration tests for the document API."""

from fastapi.testclient import TestClient

from kb_assistant.app import create_app
from kb_assistant.domain.document import MAX_CONTENT_LENGTH


def _client() -> TestClient:
    """Build a client over a fresh application instance for test isolation."""
    return TestClient(create_app())


def _document_payload(
    title: str = "Vacation policy",
    content: str = "Employees receive 25 paid vacation days per year.",
    source: str = "handbook/hr",
) -> dict[str, str]:
    """Return a valid create-document payload, overridable per test."""
    return {"title": title, "content": content, "source": source}


def test_create_then_get_document() -> None:
    """A stored document is retrievable by id with the same public fields."""
    client = _client()
    payload = _document_payload()

    created = client.post("/documents", json=payload)
    assert created.status_code == 201
    created_body = created.json()
    assert created_body["status"] == "stored"
    document_id = created_body["document_id"]
    assert document_id

    fetched = client.get(f"/documents/{document_id}")
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["document_id"] == document_id
    assert fetched_body["title"] == payload["title"]
    assert fetched_body["content"] == payload["content"]
    assert fetched_body["source"] == payload["source"]
    assert fetched_body["status"] == "stored"


def test_content_at_max_length_is_stored() -> None:
    """Content of exactly the maximum length is accepted."""
    client = _client()
    payload = _document_payload(content="a" * MAX_CONTENT_LENGTH)

    response = client.post("/documents", json=payload)

    assert response.status_code == 201
    assert response.json()["status"] == "stored"


def test_content_above_max_length_is_rejected() -> None:
    """Content one character over the maximum is rejected with a coded error."""
    client = _client()
    payload = _document_payload(content="a" * (MAX_CONTENT_LENGTH + 1))

    response = client.post("/documents", json=payload)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "content_too_long"


def test_whitespace_only_title_is_rejected() -> None:
    """A title that normalizes to an empty string is rejected."""
    client = _client()
    payload = _document_payload(title="   ")

    response = client.post("/documents", json=payload)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "title_empty"


def test_duplicate_payload_returns_existing_document() -> None:
    """The same payload twice yields one stored document and one duplicate."""
    client = _client()
    payload = _document_payload()

    first = client.post("/documents", json=payload)
    assert first.status_code == 201
    first_body = first.json()
    assert first_body["status"] == "stored"

    second = client.post("/documents", json=payload)
    assert second.status_code == 200
    second_body = second.json()
    assert second_body["status"] == "duplicate"
    assert second_body["document_id"] == first_body["document_id"]
