# Core Module Specification

## Purpose

Define the first functional slice of the knowledge-base assistant: accept a
text document over HTTP, normalize and validate it, deduplicate it, and store
it in process memory. This slice fixes the layered architecture later
homework builds on.

## Contracts

`CreateDocumentRequest` (JSON body): `title: string`, `content: string`,
`source: string` — all fields required.

`DocumentResponse` (JSON): `document_id: string`, `title: string`,
`content: string`, `source: string`, `status: string` (`stored` or
`duplicate`).

`KnowledgeDocument` (domain): frozen dataclass with `document_id: str`,
`title: str`, `content: str`, `source: str`. Limits: title <= 200 characters,
content <= 100_000 characters, source <= 100 characters. Text fields are
normalized, non-empty and valid Unicode text.

`DocumentRepository` port: `save(document, fingerprint)`,
`get(document_id)`, `find_by_fingerprint(fingerprint)`.

## Behaviour

### Ingest pipeline

1. Receive `title`, `content`, `source`; normalize each (unify CRLF and CR to
LF; collapse runs of spaces, tabs and U+00A0 to one space; collapse 3+ line
breaks to two, including when horizontal whitespace sits between them; strip)
and validate non-emptiness, Unicode validity and limits.
2. Compute a fingerprint: SHA-256 of `json.dumps([title, content, source],
ensure_ascii=False)` over normalized values.
3. Look up the fingerprint. If a document exists, return its `document_id`
with status `duplicate` and store nothing.
4. Otherwise create the document with a generated id, save it under that id
and its fingerprint, and return status `stored`.

### Duplicate handling

Duplicates are detected by fingerprint only, not by title or source. The
response repeats the existing `document_id`, so clients can treat a duplicate
as idempotent success without creating a second copy.

### Status values

- `stored` — newly persisted document; HTTP 201.
- `duplicate` — equivalent document already existed; HTTP 200.
- `not_found` — unknown id on GET; HTTP 404.

Validation failures return HTTP 422 with `detail = {"code", "message"}`,
where `code` is one of `title_empty`, `title_too_long`, `content_empty`,
`content_too_long`, `source_empty`, `source_too_long`, or
`{field}_invalid_unicode` for a field that contains a lone surrogate and
therefore cannot be encoded as UTF-8.

`DocumentService.get` returns the stored document or `None`; missing ids map
to HTTP 404 with detail code `not_found`.

## Constraints

- Storage is in-memory only, scoped to one process; no database, no files.
- No LLM calls, embeddings, retrieval or ranking in this slice.
- `kb_assistant.domain` is pure Python (stdlib only): it must not import
`fastapi`, `pydantic`, or any other layer. `application` may import `domain`
only; `infrastructure` may import `domain`; `api` may import `application`
and `domain`.
- Out of scope: persistence, authentication, updates and deletes,
pagination, search, and concurrency guarantees.
