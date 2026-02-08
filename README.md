# Orders API (FastAPI)

Сервис управления заказами с JWT-аутентификацией, Redis-кешированием, RabbitMQ event-bus и Celery worker.

## Стек
- FastAPI + Pydantic
- PostgreSQL (SQLAlchemy + Alembic)
- Redis (cache, rate limiting, idempotency keys)
- RabbitMQ (event bus)
- Celery (background tasks)
- Docker Compose

## Архитектура
- API создает заказ и пишет событие `new_order` в таблицу outbox в той же транзакции.
- Отдельный процесс `outbox-dispatcher` читает outbox и публикует события в RabbitMQ.
- Отдельный `consumer` читает RabbitMQ, применяет idempotency-check и запускает Celery задачу `process_order`.
- Celery выполняет фоновую обработку заказа.
- `OrderCreated` хранится как application event, а outbox — как отдельная delivery-модель (`OutboxRecord`).
- Порты (`application/ports`) зависят от domain entities, а не от ORM-моделей.
- Domain entities реализованы как `dataclass` (без Pydantic/ORM).
- Pydantic-схемы находятся только в `presentation/schemas`.
- ORM-модели и SQLAlchemy-репозитории находятся только в `infrastructure/db`.

## Структура проекта
```text
app/
  presentation/         # FastAPI routes + DI
    schemas/            # Pydantic request/response models
  application/          # use-cases, ports, application events/dto
  domain/               # business entities and domain policies
  infrastructure/       # db, cache, messaging, config, security, worker
```

## Запуск
1. Создайте `.env` на основе `.env.example`.
2. Запустите проект:
```bash
docker compose up --build
```
3. Swagger UI: `http://localhost:8000/docs`

## Локальный запуск
```bash
uv sync
uv run uvicorn app.main:app --reload
```

## Полезные команды
```bash
make up
make logs
make down
make migrate
make ps
```

## Эндпоинты
- `POST /register/` — регистрация пользователя
- `POST /token/` — OAuth2 Password Flow, получение access/refresh
- `POST /token/refresh/` — refresh пары токенов
- `POST /token/logout/` — отзыв refresh token
- `POST /orders/` — создание заказа (auth required)
- `GET /orders/{order_id}/` — получение заказа, сначала из Redis (TTL=300s)
- `PATCH /orders/{order_id}/` — обновление статуса заказа
- `GET /orders/user/{user_id}/` — список заказов пользователя

## Ошибки API
- `401` — неверные credentials/token
- `403` — доступ запрещен
- `404` — сущность не найдена
- `409` — конфликт (например, повторный email или невалидный переход статуса)

## Бизнес-правила статусов
- `PENDING -> PAID | CANCELED`
- `PAID -> SHIPPED | CANCELED`
- `SHIPPED` и `CANCELED` — терминальные

## Миграции
При старте API контейнера выполняется `alembic upgrade head`.
