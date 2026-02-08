from alembic.op import create_table, create_index, drop_index, drop_table, execute
from sqlalchemy import (
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    text,
    Enum,
)
from sqlalchemy.dialects.postgresql import UUID


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    create_table(
        'users',
        Column('id', Integer(), primary_key=True),
        Column('email', String(length=255), nullable=False),
        Column('hashed_password', String(length=255), nullable=False),
        Column('created_at', DateTime(timezone=True), server_default=text('now()')),
    )
    create_index('ix_users_email', 'users', ['email'], unique=True)

    create_table(
        'orders',
        Column('id', UUID(as_uuid=True), primary_key=True),
        Column('user_id', Integer(), ForeignKey('users.id'), nullable=False),
        Column('items', JSON(), nullable=False),
        Column('total_price', Float(), nullable=False),
        Column(
            'status',
            Enum('PENDING', 'PAID', 'SHIPPED', 'CANCELED', name='order_status'),
            nullable=False,
        ),
        Column('created_at', DateTime(timezone=True), server_default=text('now()')),
    )
    create_index('ix_orders_user_id', 'orders', ['user_id'], unique=False)


def downgrade() -> None:
    drop_index('ix_orders_user_id', table_name='orders')
    drop_table('orders')
    execute('DROP TYPE IF EXISTS order_status')
    drop_index('ix_users_email', table_name='users')
    drop_table('users')
