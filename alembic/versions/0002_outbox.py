from alembic.op import create_table, create_index, drop_index, drop_table, execute
from sqlalchemy import Column, DateTime, Integer, JSON, String, Text, text, Enum
from sqlalchemy.dialects.postgresql import UUID


revision = '0002'
down_revision = '0001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    create_table(
        'outbox_events',
        Column('id', UUID(as_uuid=True), primary_key=True),
        Column('event_type', String(length=100), nullable=False),
        Column('payload', JSON(), nullable=False),
        Column(
            'status',
            Enum('PENDING', 'SENT', 'FAILED', name='outbox_status'),
            nullable=False,
        ),
        Column('retry_count', Integer(), nullable=False, server_default=text('0')),
        Column('last_error', Text(), nullable=True),
        Column(
            'created_at',
            DateTime(timezone=True),
            server_default=text('now()'),
            nullable=False,
        ),
        Column('published_at', DateTime(timezone=True), nullable=True),
    )
    create_index(
        'ix_outbox_events_event_type', 'outbox_events', ['event_type'], unique=False
    )
    create_index('ix_outbox_events_status', 'outbox_events', ['status'], unique=False)


def downgrade() -> None:
    drop_index('ix_outbox_events_status', table_name='outbox_events')
    drop_index('ix_outbox_events_event_type', table_name='outbox_events')
    drop_table('outbox_events')
    execute('DROP TYPE IF EXISTS outbox_status')
