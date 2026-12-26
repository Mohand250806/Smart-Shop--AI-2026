"""Add guest_session_id to chat_sessions and provenance fields to price_history

Revision ID: 0002_guest_chat_price_src
Revises: 0001_initial_schema
Create Date: 2026-11-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_guest_chat_price_src"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "chat_sessions",
        sa.Column("guest_session_id", sa.String(length=128), nullable=True),
    )
    op.create_index("ix_chat_sessions_guest_session_id", "chat_sessions", ["guest_session_id"])
    op.create_index(
        "ix_chat_sessions_guest_updated",
        "chat_sessions",
        ["guest_session_id", "updated_at"],
    )

    op.add_column(
        "price_history",
        sa.Column("source_provider", sa.String(length=40), nullable=False, server_default="database"),
    )
    op.add_column(
        "price_history",
        sa.Column("is_reference_seed", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column("price_history", "is_reference_seed")
    op.drop_column("price_history", "source_provider")
    op.drop_index("ix_chat_sessions_guest_updated", table_name="chat_sessions")
    op.drop_index("ix_chat_sessions_guest_session_id", table_name="chat_sessions")
    op.drop_column("chat_sessions", "guest_session_id")
