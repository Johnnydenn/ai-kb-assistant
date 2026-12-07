# Сигнатуры объектов `src/`

Файл сгенерирован `scripts/gen_signatures.py`, руками не править.

## Сводка по файлам

| Путь | Классы | Функции |
| --- | --- | --- |
| `src/kb_assistant/__init__.py` | 0 | 0 |
| `src/kb_assistant/api/__init__.py` | 0 | 0 |
| `src/kb_assistant/api/documents.py` | 2 | 4 |
| `src/kb_assistant/app.py` | 0 | 1 |
| `src/kb_assistant/application/__init__.py` | 0 | 0 |
| `src/kb_assistant/application/documents.py` | 2 | 2 |
| `src/kb_assistant/config.py` | 1 | 1 |
| `src/kb_assistant/domain/__init__.py` | 0 | 0 |
| `src/kb_assistant/domain/document.py` | 2 | 2 |
| `src/kb_assistant/domain/ports.py` | 1 | 0 |
| `src/kb_assistant/infrastructure/__init__.py` | 0 | 0 |
| `src/kb_assistant/infrastructure/memory.py` | 1 | 0 |

## `src/kb_assistant/api/documents.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class CreateDocumentRequest` | `(BaseModel)` | 12 | 0 |
| `class DocumentResponse` | `(BaseModel)` | 20 | 1 |
| `get_document_service` | `(request: Request)` | 33 | 0 |
| `_to_response` | `(document: KnowledgeDocument, status_value: str)` | 38 | 2 |
| `create_document` | `(payload: CreateDocumentRequest, service: Annotated[DocumentService, Depends(get_document_service)], response: Response)` | 50 | 0 |
| `read_document` | `(document_id: str, service: Annotated[DocumentService, Depends(get_document_service)])` | 80 | 0 |

## `src/kb_assistant/app.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `create_app` | `(settings: Settings \| None = None)` | 12 | 2 |

## `src/kb_assistant/application/documents.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class IngestResult` | — | 14 | 2 |
| `_default_id_factory` | `()` | 21 | 0 |
| `_fingerprint` | `(document: KnowledgeDocument)` | 26 | 1 |
| `class DocumentService` | — | 35 | 1 |
| `DocumentService.__init__` | `(self, repository: DocumentRepository, id_factory: Callable[[], str] \| None = None)` | 38 | 1 |
| `DocumentService.ingest` | `(self, title: str, content: str, source: str)` | 47 | 1 |
| `DocumentService.get` | `(self, document_id: str)` | 73 | 11 |

## `src/kb_assistant/config.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class Settings` | `(BaseSettings)` | 8 | 1 |
| `get_settings` | `()` | 24 | 1 |

## `src/kb_assistant/domain/document.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class DocumentValidationError` | `(ValueError)` | 16 | 2 |
| `DocumentValidationError.__init__` | `(self, code: str, message: str)` | 19 | 1 |
| `normalize_text` | `(text: str)` | 25 | 3 |
| `class KnowledgeDocument` | — | 38 | 1 |
| `KnowledgeDocument.create` | `(cls, document_id: str, title: str, content: str, source: str)` | 47 | 1 |
| `_validate_text` | `(value: str, max_length: int, field: str)` | 75 | 3 |

## `src/kb_assistant/domain/ports.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class DocumentRepository` | `(Protocol)` | 9 | 0 |
| `DocumentRepository.save` | `(self, document: KnowledgeDocument, fingerprint: str)` | 12 | 1 |
| `DocumentRepository.get` | `(self, document_id: str)` | 16 | 11 |
| `DocumentRepository.find_by_fingerprint` | `(self, fingerprint: str)` | 20 | 1 |

## `src/kb_assistant/infrastructure/memory.py`

| Объект | Аргументы | Строка | Вызовов |
| --- | --- | --- | --- |
| `class InMemoryDocumentRepository` | — | 6 | 1 |
| `InMemoryDocumentRepository.__init__` | `(self)` | 9 | 1 |
| `InMemoryDocumentRepository.save` | `(self, document: KnowledgeDocument, fingerprint: str)` | 14 | 1 |
| `InMemoryDocumentRepository.get` | `(self, document_id: str)` | 19 | 11 |
| `InMemoryDocumentRepository.find_by_fingerprint` | `(self, fingerprint: str)` | 23 | 1 |

## Кандидаты в мёртвый код

Функции и методы без вызовов в `src/` и `tests/`, кроме `__init__`, `main`, `health` и `test_*`. Декораторы и передача по ссылке не учитываются.

| Объект | Файл | Строка |
| --- | --- | --- |
| `get_document_service` | `src/kb_assistant/api/documents.py` | 33 |
| `create_document` | `src/kb_assistant/api/documents.py` | 50 |
| `read_document` | `src/kb_assistant/api/documents.py` | 80 |
| `_default_id_factory` | `src/kb_assistant/application/documents.py` | 21 |
