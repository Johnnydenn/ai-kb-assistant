"""Property-based tests for text normalization and the document HTTP API.

Every test goes through a public seam: ``normalize_text`` from the domain or the
HTTP API built by ``create_app``. Nothing private is imported and nothing is mocked.
"""

import json
import re

import httpx
from fastapi.testclient import TestClient
from hypothesis import given, settings
from hypothesis import strategies as st

from kb_assistant.app import create_app
from kb_assistant.domain.document import MAX_CONTENT_LENGTH, normalize_text

# One profile for the whole module: 300 examples reach both known defects quickly, and
# the default wall-clock deadline is too tight for text strategies on a cold start.
# ``settings`` is the settings class itself in hypothesis 6.x, so the instance below is
# also the decorator applied to every test.
PROPERTY_SETTINGS = settings(max_examples=300, deadline=None)

# Mixed line breaks and horizontal whitespace: the blank-line defect is reachable
# within a handful of examples instead of waiting for rare long strings.
_WHITESPACE_ALPHABET = st.sampled_from(["\r", "\n", " ", "\t", "\u00a0", "a", "b"])

# Three or more line breaks (CRLF, CR or LF), horizontal whitespace allowed between them.
_EXCESS_LINE_BREAKS = re.compile(r"(?:\r\n|\r|\n)(?:[ \t\u00a0]*(?:\r\n|\r|\n)){2,}")

_FIELDS = ("title", "content", "source")
_VALID_BASE_PAYLOAD = {
    "title": "Vacation policy",
    "content": "Employees receive 25 paid vacation days per year.",
    "source": "handbook/hr",
}
# Exactly one surrogate code point: JSON decodes a high/low pair into a valid astral
# character, and only an unpaired surrogate cannot be encoded as UTF-8.
_SURROGATE_TEXT = st.text(
    alphabet=st.characters(min_codepoint=0xD800, max_codepoint=0xDFFF),
    min_size=1,
    max_size=1,
)


def _non_blank_text(max_size: int) -> st.SearchStrategy[str]:
    """Return text that survives normalization as a non-empty value."""
    return st.text(max_size=max_size).filter(lambda value: value.strip())


_CONTENT = st.one_of(
    _non_blank_text(100),
    # Explicit near-boundary cases: exactly at the limit and one over it.
    st.sampled_from(["a" * MAX_CONTENT_LENGTH, "a" * (MAX_CONTENT_LENGTH + 1)]),
)


def _client() -> TestClient:
    """Build a client over a fresh application instance for per-example isolation."""
    return TestClient(create_app())


def _post_raw(client: TestClient, payload: dict[str, str]) -> httpx.Response:
    """POST a payload with ASCII escapes so lone surrogates reach the server as-is."""
    body = json.dumps(payload, ensure_ascii=True).encode("ascii")
    return client.post("/documents", content=body, headers={"Content-Type": "application/json"})


@given(st.text())
@settings(PROPERTY_SETTINGS)
def test_normalize_text_is_idempotent(text: str) -> None:
    """Normalizing an already normalized text changes nothing."""
    once = normalize_text(text)
    assert normalize_text(once) == once


@given(st.text(alphabet=_WHITESPACE_ALPHABET))
@settings(PROPERTY_SETTINGS)
def test_normalized_text_has_no_excess_line_breaks(text: str) -> None:
    """Normalized text never keeps a run of three or more line breaks."""
    assert _EXCESS_LINE_BREAKS.search(normalize_text(text)) is None


@given(st.text())
@settings(PROPERTY_SETTINGS)
def test_normalized_text_never_contains_carriage_return(text: str) -> None:
    """Line breaks are unified to LF, so no carriage return survives normalization."""
    assert "\r" not in normalize_text(text)


@given(st.text(max_size=50), st.text(max_size=50), st.text(max_size=50))
@settings(PROPERTY_SETTINGS)
def test_create_then_get_roundtrips_fields(title: str, content: str, source: str) -> None:
    """A document accepted by POST is returned unchanged by GET."""
    client = _client()
    created = client.post(
        "/documents",
        json={"title": title, "content": content, "source": source},
    )

    assert created.status_code in (201, 422), created.text
    if created.status_code == 422:
        return

    created_body = created.json()
    assert created_body["status"] == "stored"

    fetched = client.get(f"/documents/{created_body['document_id']}")

    assert fetched.status_code == 200
    assert fetched.json() == created_body


@given(_CONTENT)
@settings(PROPERTY_SETTINGS)
def test_content_length_boundary(content: str) -> None:
    """Content at the limit is stored; longer content is rejected, never a 500."""
    response = _client().post("/documents", json={**_VALID_BASE_PAYLOAD, "content": content})

    assert response.status_code in (201, 422), response.text
    if response.status_code == 201:
        assert len(response.json()["content"]) <= MAX_CONTENT_LENGTH
        return

    assert response.json()["detail"]["code"] == "content_too_long"
    # Normalization never lengthens text, so only content longer than the raw limit
    # can exceed the limit after normalization: this pins the exact boundary.
    assert len(content) > MAX_CONTENT_LENGTH


@given(field=st.sampled_from(_FIELDS), text=_SURROGATE_TEXT)
@settings(PROPERTY_SETTINGS)
def test_lone_surrogates_are_rejected_with_validation_error(field: str, text: str) -> None:
    """A field that cannot be encoded as UTF-8 is a 422 validation error, never a 500."""
    payload = {**_VALID_BASE_PAYLOAD, field: text}

    response = _post_raw(_client(), payload)

    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == f"{field}_invalid_unicode"
