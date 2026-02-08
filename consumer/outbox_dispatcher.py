import asyncio

from app.infrastructure.db import uow_factory
from app.infrastructure.messaging import (
    RabbitMQEventPublisher,
    create_rabbitmq_connection,
)
from app.infrastructure.services import OutboxDispatcher


async def main() -> None:
    connection = await create_rabbitmq_connection()
    async with connection:
        publisher = RabbitMQEventPublisher(connection)
        dispatcher = OutboxDispatcher(uow_factory, publisher)
        await dispatcher.run_forever()


if __name__ == '__main__':
    asyncio.run(main())
