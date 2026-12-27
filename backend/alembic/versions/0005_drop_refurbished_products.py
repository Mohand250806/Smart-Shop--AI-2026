"""Drop refurbished_products table completely.

Revision ID: 0005_drop_refurb
Revises: 0004_phase9_hub
Create Date: 2026-12-27
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0005_drop_refurb"
down_revision: Union[str, None] = "0004_phase9_hub"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Safely drop indexes and table for the removed Refurbished Products feature."""
    op.execute("DROP INDEX IF EXISTS ix_refurbished_products_category")
    op.execute("DROP INDEX IF EXISTS ix_refurbished_product")
    op.execute("DROP TABLE IF EXISTS refurbished_products")


def downgrade() -> None:
    """Restore refurbished_products table structure if rolled back."""
    op.create_table(
        "refurbished_products",
        sa.Column("id", sa.Integer(), primary_key=True, nullable=False),
        sa.Column("product_id", sa.Integer(), sa.ForeignKey("products.id", ondelete="CASCADE"), nullable=True),
        sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("brand", sa.String(length=120), nullable=True),
        sa.Column("category", sa.String(length=80), nullable=True),
        sa.Column("seller_name", sa.String(length=120), nullable=True),
        sa.Column("condition_type", sa.String(length=40), nullable=False, server_default="Refurbished"),
        sa.Column("condition_grade", sa.String(length=60), nullable=False),
        sa.Column("condition_details", sa.Text(), nullable=True),
        sa.Column("warranty_info", sa.String(length=200), nullable=True),
        sa.Column("return_policy", sa.String(length=240), nullable=True),
        sa.Column("refurbished_price", sa.Float(), nullable=False),
        sa.Column("new_reference_price", sa.Float(), nullable=True),
        sa.Column("savings_percent", sa.Float(), nullable=True),
        sa.Column("currency", sa.String(length=10), nullable=False, server_default="INR"),
        sa.Column("availability", sa.String(length=60), nullable=False, server_default="In Stock"),
        sa.Column("product_url", sa.String(length=1024), nullable=False),
        sa.Column("source_provider", sa.String(length=40), nullable=False, server_default="database"),
        sa.Column("is_reference_seed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("refurbished_price > 0", name="ck_refurbished_price_positive"),
    )
    op.create_index("ix_refurbished_product", "refurbished_products", ["product_id", "refurbished_price"])
    op.create_index("ix_refurbished_products_category", "refurbished_products", ["category"])
