# Читает message из RabbitMQ и запускает фоновые задачи Celery

import asyncio
import json
from aio_pika import connect_robust, IncomingMessage
from redis.asyncio import Redis

from app.infrastructure import settings
from app.infrastructure.tasks import celery_app

PROCESSED_EVENT_TTL_SECONDS = 60 * 60 * 24


def _processed_key(event_id: str) -> str:
    return f'consumer:processed:{event_id}'


async def _is_processed(redis: Redis, event_id: str) -> bool:
    return bool(await redis.exists(_processed_key(event_id)))


async def _mark_processed(redis: Redis, event_id: str) -> None:
    await redis.set(_processed_key(event_id), '1', ex=PROCESSED_EVENT_TTL_SECONDS)


async def handle_message(message: IncomingMessage, redis: Redis) -> None:
    async with message.process():
        payload = json.loads(message.body.decode('utf-8'))
        if payload.get('event') != 'new_order':
            return

        order_id = payload.get('order_id')
        event_id = payload.get('event_id') or message.message_id
        if not order_id:
            return

        if event_id and await _is_processed(redis, event_id):
            return

        celery_app.send_task('process_order', args=[order_id])
        if event_id:
            await _mark_processed(redis, event_id)


async def main() -> None:
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    connection = await connect_robust(settings.rabbitmq_url)
    async with connection, redis:
        channel = await connection.channel()
        queue = await channel.declare_queue(settings.rabbitmq_queue, durable=True)
        await queue.consume(lambda message: handle_message(message, redis))
        await asyncio.Future()


if __name__ == '__main__':
    asyncio.run(main())
