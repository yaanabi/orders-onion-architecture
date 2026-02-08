# Orders API (FastAPI)

Сервис управления заказами с JWT-аутентификацией, Redis-кешированием, RabbitMQ event-bus и Celery worker.

## Стек
- FastAPI + Pydantic
- PostgreSQL (SQLAlchemy + Alembic)
- Redis (cache, rate limiting, idempotency keys)
- RabbitMQ (event bus)
- Celery (background tasks)
- Docker Compose
- ruff для style checking

## Архитектура
- Clean architecture, луковая архитектура с четким направлением зависимостей в ядро, внутренние слои не знают о внешних
- Presentation и Infra слои связаны через `composition root`(deps.py)
- UoW создает и управляет жизненным циклом session и репозиториев
- API создает заказ и пишет событие `new_order` в таблицу outbox в той же транзакции.
- Отдельный процесс `outbox-dispatcher` читает outbox и публикует события в RabbitMQ.
- Отдельный `consumer` читает RabbitMQ, применяет idempotency-check и запускает Celery задачу `process_order`.
- Celery выполняет фоновую обработку заказа.
- `OrderCreated` хранится как application event, а outbox как отдельная delivery-модель (`OutboxRecord`).

## Запуск
1. Создайте `.env` на основе `.env.example`(просто скопировать можно не меняя).
2. Запустите проект(Для linux make в build-essential):
```bash
make full-build
make up
make logs
```
Если не линукс тогда надо просто копировать make команды и писать их вручную 
```bash
docker compose -f docker-compose.yml build --no-cache
docker compose -f docker-compose.yml up -d --remove-orphans
docker compose -f docker-compose.yml logs --tail=100 -f
```
3. Swagger UI: `http://localhost:8000/docs`
Чтобы посмотреть что celery обработала таску: 
```bash
docker compose -f docker-compose.yml logs --tail=100 -f celery
```
```bash
make logs name=celery
```

## Все make команды
```bash
make help
```


## Бизнес-правила статусов
- `PENDING -> PAID или CANCELED`
- `PAID -> SHIPPED или CANCELED`
- `SHIPPED` и `CANCELED` конечные
