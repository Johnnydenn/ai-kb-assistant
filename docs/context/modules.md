# Модули проекта

Карта ответственности: что где лежит и за что отвечает. Точные сигнатуры — в
[`signatures.md`](signatures.md) (файл генерируется скриптом, здесь их не дублируем).

## Слои и модули

| Слой | Модуль | Ответственность | Публичное |
| --- | --- | --- | --- |
| `domain` | `domain/document.py` | Сущность `KnowledgeDocument`, нормализация текста, валидация и коды ошибок | `KnowledgeDocument`, `normalize_text`, `DocumentValidationError`, лимиты |
| `domain` | `domain/ports.py` | Порт хранилища документов (`DocumentRepository`) | Protocol с методами `save`, `get`, `find_by_fingerprint` |
| `application` | `application/documents.py` | Сценарий приёма документа: нормализация → отпечаток → поиск дубликата → сохранение | `DocumentService`, `IngestResult` |
| `infrastructure` | `infrastructure/memory.py` | In-memory адаптер порта (два словаря: по id и по отпечатку) | `InMemoryDocumentRepository` |
| `api` | `api/documents.py` | HTTP-контракт: `POST /documents`, `GET /documents/{id}`, маппинг ошибок в коды | `documents_router` |
| `—` | `app.py` | Composition root: собирает сервис с адаптером, подключает роутер, `/health` | `create_app`, `app` |
| `—` | `config.py` | Настройки из окружения и `.env` через `pydantic-settings` | `Settings`, `get_settings` |
| `—` | `__init__.py` | Версия пакета | `__version__` |

## Правила

- `domain` не импортирует `fastapi`, `pydantic` и другие слои — только stdlib.
- `application` знает только порты домена, но не знает, что за ними словарь или БД.
- `infrastructure` реализует порты; `api` переводит HTTP в вызовы сценариев.
- Новые публичные функции и классы появляются в `signatures.md` после
  `python scripts/gen_signatures.py` — руками этот файл не правится.

## Чего в проекте пока нет

Осознанно отсутствует на неделе 2, чтобы диффы оставались маленькими:

- базы данных и вообще любой персистентности — хранилище живёт в памяти процесса;
- вызовов LLM, эмбеддингов, поиска и ранжирования — это неделя 3;
- аутентификации, обновления и удаления документов, пагинации;
- фоновых задач и очередей.

## Где что менять

| Задача | Куда идти |
| --- | --- |
| Изменить правила валидации или нормализации | `domain/document.py` |
| Добавить новый сценарий (например, удаление документа) | `application/documents.py` + порт |
| Заменить хранилище на БД | новый адаптер в `infrastructure/`, порт не меняется |
| Добавить эндпоинт | `api/documents.py` |
| Добавить настройку | `config.py` + `.env.example` |
