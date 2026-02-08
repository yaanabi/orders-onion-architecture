import asyncio
import logging

from app.application.ports import EventBusPublisher, UnitOfWorkFactory
from app.infrastructure import settings


logger = logging.getLogger(__name__)


class OutboxDispatcher:
    """Публикует pending записи outbox в event-bus"""

    def __init__(
        self, uow_factory: UnitOfWorkFactory, publisher: EventBusPublisher
    ) -> None:
        self._uow_factory = uow_factory
        self._publisher = publisher

    async def dispatch_once(self) -> int:
        async with self._uow_factory() as uow:
            records = await uow.outbox.lock_pending(
                limit=settings.outbox_batch_size,
                max_retries=settings.outbox_max_retries,
            )
            if not records:
                return 0

            for record in records:
                payload = dict(record.payload)
                try:
                    await self._publisher.publish(
                        event_type=record.event_type,
                        payload=payload,
                        message_id=str(record.id),
                    )
                    await uow.outbox.mark_sent(record)
                except Exception as exc:
                    logger.exception(
                        f'Failed to publish outbox record {record.id}, error: {str(exc)}'
                    )
                    # Сохраняю запись для повторной отправки с ограничением по ретраям.
                    await uow.outbox.mark_failed(record, str(exc))
            return len(records)

    async def run_forever(self) -> None:
        while True:
            sent = await self.dispatch_once()
            if sent == 0:
                await asyncio.sleep(settings.outbox_poll_interval_seconds)
