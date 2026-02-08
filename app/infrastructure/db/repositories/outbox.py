from datetime import datetime, UTC
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.dto import OutboxRecord, OutboxRecordStatus
from app.infrastructure.db.models import OutboxRecordModel


class SQLAlchemyOutboxRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, record: OutboxRecord) -> OutboxRecord:
        model = OutboxRecordModel(
            event_type=record.event_type,
            payload=record.payload,
            status=record.status,
            retry_count=record.retry_count,
            last_error=record.last_error,
            published_at=record.published_at,
        )
        self._session.add(model)
        await self._session.flush()
        return self._to_record(model)

    async def lock_pending(self, limit: int, max_retries: int) -> list[OutboxRecord]:
        result = await self._session.execute(
            select(OutboxRecordModel)
            .where(
                OutboxRecordModel.status.in_(
                    [OutboxRecordStatus.PENDING, OutboxRecordStatus.FAILED]
                ),
                OutboxRecordModel.retry_count < max_retries,
            )
            .order_by(OutboxRecordModel.created_at.asc())
            .with_for_update(skip_locked=True)
            .limit(limit)
        )
        return [self._to_record(model) for model in result.scalars().all()]

    async def mark_sent(self, record: OutboxRecord) -> None:
        if record.id is None:
            raise ValueError('Outbox record id is required to mark as sent')
        await self._session.execute(
            update(OutboxRecordModel)
            .where(OutboxRecordModel.id == record.id)
            .values(
                status=OutboxRecordStatus.SENT.value,
                published_at=datetime.now(UTC),
                last_error=None,
            )
        )

    async def mark_failed(self, record: OutboxRecord, error: str) -> None:
        if record.id is None:
            raise ValueError('Outbox record id is required to mark as failed')
        await self._session.execute(
            update(OutboxRecordModel)
            .where(OutboxRecordModel.id == record.id)
            .values(
                status=OutboxRecordStatus.FAILED.value,
                retry_count=record.retry_count + 1,
                last_error=error[:1024],
            )
        )

    @staticmethod
    def _to_record(model: OutboxRecordModel) -> OutboxRecord:
        return OutboxRecord(
            id=model.id,
            event_type=model.event_type,
            payload=model.payload,
            status=model.status,
            retry_count=model.retry_count,
            last_error=model.last_error,
            created_at=model.created_at,
            published_at=model.published_at,
        )
