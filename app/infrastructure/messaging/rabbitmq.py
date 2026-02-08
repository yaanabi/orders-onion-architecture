import json
from typing import Any
from aio_pika import Message, connect_robust
from aio_pika.abc import AbstractRobustConnection

from app.infrastructure import settings


class RabbitMQEventPublisher:
    def __init__(self, connection: AbstractRobustConnection) -> None:
        self._connection = connection

    async def publish(
        self,
        event_type: str,
        payload: dict[str, Any],
        message_id: str | None = None,
    ) -> None:
        channel = await self._connection.channel(publisher_confirms=True)
        queue = await channel.declare_queue(settings.rabbitmq_queue, durable=True)
        body = dict(payload)
        body['event'] = event_type
        if message_id:
            body['event_id'] = message_id
        await channel.default_exchange.publish(
            Message(
                body=json.dumps(body).encode('utf-8'),
                content_type='application/json',
                message_id=message_id,
                delivery_mode=2,
            ),
            routing_key=queue.name,
        )
        # durable + persistent delivery mode чтоб была гарантия доставки
        await channel.close()


async def create_rabbitmq_connection() -> AbstractRobustConnection:
    return await connect_robust(settings.rabbitmq_url)
