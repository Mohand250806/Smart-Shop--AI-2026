"""Add Phase 9 guest ownership, alert tracking, notification dedup, offers & refurbished metadata

Revision ID: 0004_phase9_hub
Revises: 0003_review_intel_yt
Create Date: 2026-11-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_phase9_hub"
down_revision: Union[str, None] = "0003_review_intel_yt"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


JSONType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    # Wishlists: allow guest sessions while preserving unique constraints
    op.alter_column("wishlists", "user_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("wishlists", sa.Column("guest_session_id", sa.String(length=128), nullable=True))
    op.create_index("ix_wishlists_guest_session_id", "wishlists", ["guest_session_id"])
    op.create_index("ix_wishlist_guest_created", "wishlists", ["guest_session_id", "created_at"])
    op.create_unique_constraint("uq_wishlist_guest_product", "wishlists", ["guest_session_id", "product_id"])

    # Price Alerts: guest sessions, retailer scope, % drops, evaluation history
    op.alter_column("price_alerts", "user_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("price_alerts", sa.Column("guest_session_id", sa.String(length=128), nullable=True))
    op.add_column(
        "price_alerts",
        sa.Column("store_id", sa.Integer(), sa.ForeignKey("stores.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column("price_alerts", sa.Column("target_drop_percent", sa.Float(), nullable=True))
    op.add_column("price_alerts", sa.Column("baseline_price", sa.Float(), nullable=True))
    op.add_column("price_alerts", sa.Column("last_evaluated_price", sa.Float(), nullable=True))
    op.add_column("price_alerts", sa.Column("last_evaluated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("price_alerts", sa.Column("last_triggered_price", sa.Float(), nullable=True))
    op.add_column(
        "price_alerts",
        sa.Column("alert_status", sa.String(length=24), nullable=False, server_default="active"),
    )
    op.add_column(
        "price_alerts",
        sa.Column("trigger_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "price_alerts",
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_check_constraint(
        "ck_price_alert_drop_pct_range",
        "price_alerts",
        "target_drop_percent IS NULL OR (target_drop_percent > 0 AND target_drop_percent < 100)",
    )
    op.create_index("ix_price_alerts_guest_session_id", "price_alerts", ["guest_session_id"])
    op.create_index("ix_price_alert_guest_active", "price_alerts", ["guest_session_id", "is_active"])

    # Notifications: guest sessions, alert reference & duplicate protection
    op.alter_column("notifications", "user_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("notifications", sa.Column("guest_session_id", sa.String(length=128), nullable=True))
    op.add_column(
        "notifications",
        sa.Column("price_alert_id", sa.Integer(), sa.ForeignKey("price_alerts.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column("notifications", sa.Column("dedup_key", sa.String(length=128), nullable=True))
    op.add_column("notifications", sa.Column("metadata_json", JSONType, nullable=True))
    op.create_index("ix_notifications_guest_session_id", "notifications", ["guest_session_id"])
    op.create_index("ix_notifications_guest_read", "notifications", ["guest_session_id", "is_read", "created_at"])
    op.create_index("ix_notifications_dedup_key", "notifications", ["dedup_key"])

    # Offers: pricing details, numeric discount, coupon verification, dedup hash & provenance
    op.add_column("offers", sa.Column("product_name", sa.String(length=240), nullable=True))
    op.add_column("offers", sa.Column("retailer_name", sa.String(length=120), nullable=True))
    op.add_column("offers", sa.Column("coupon_verified", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("offers", sa.Column("original_price", sa.Float(), nullable=True))
    op.add_column("offers", sa.Column("offer_price", sa.Float(), nullable=True))
    op.add_column("offers", sa.Column("discount_percent", sa.Float(), nullable=True))
    op.add_column("offers", sa.Column("offer_hash", sa.String(length=64), nullable=True))
    op.add_column("offers", sa.Column("is_reference_seed", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column(
        "offers",
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_offers_offer_hash", "offers", ["offer_hash"])
    op.create_unique_constraint("uq_offers_offer_hash", "offers", ["offer_hash"])
    op.create_index("ix_offers_category_discount", "offers", ["category", "discount_percent"])

    # Refurbished products: optional warranty/return policies (no fake defaults) & seller/category metadata
    op.alter_column("refurbished_products", "warranty_info", existing_type=sa.String(length=200), nullable=True)
    op.add_column("refurbished_products", sa.Column("brand", sa.String(length=120), nullable=True))
    op.add_column("refurbished_products", sa.Column("category", sa.String(length=80), nullable=True))
    op.add_column("refurbished_products", sa.Column("seller_name", sa.String(length=120), nullable=True))
    op.add_column("refurbished_products", sa.Column("return_policy", sa.String(length=240), nullable=True))
    op.add_column("refurbished_products", sa.Column("is_reference_seed", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column(
        "refurbished_products",
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_refurbished_products_category", "refurbished_products", ["category"])


def downgrade() -> None:
    op.drop_index("ix_refurbished_products_category", table_name="refurbished_products")
    op.drop_column("refurbished_products", "last_verified_at")
    op.drop_column("refurbished_products", "is_reference_seed")
    op.drop_column("refurbished_products", "return_policy")
    op.drop_column("refurbished_products", "seller_name")
    op.drop_column("refurbished_products", "category")
    op.drop_column("refurbished_products", "brand")
    op.alter_column("refurbished_products", "warranty_info", existing_type=sa.String(length=200), nullable=False)

    op.drop_index("ix_offers_category_discount", table_name="offers")
    op.drop_constraint("uq_offers_offer_hash", "offers", type_="unique")
    op.drop_index("ix_offers_offer_hash", table_name="offers")
    op.drop_column("offers", "last_verified_at")
    op.drop_column("offers", "is_reference_seed")
    op.drop_column("offers", "offer_hash")
    op.drop_column("offers", "discount_percent")
    op.drop_column("offers", "offer_price")
    op.drop_column("offers", "original_price")
    op.drop_column("offers", "coupon_verified")
    op.drop_column("offers", "retailer_name")
    op.drop_column("offers", "product_name")

    op.drop_index("ix_notifications_dedup_key", table_name="notifications")
    op.drop_index("ix_notifications_guest_read", table_name="notifications")
    op.drop_index("ix_notifications_guest_session_id", table_name="notifications")
    op.drop_column("notifications", "metadata_json")
    op.drop_column("notifications", "dedup_key")
    op.drop_column("notifications", "price_alert_id")
    op.drop_column("notifications", "guest_session_id")
    op.alter_column("notifications", "user_id", existing_type=sa.Integer(), nullable=False)

    op.drop_index("ix_price_alert_guest_active", table_name="price_alerts")
    op.drop_index("ix_price_alerts_guest_session_id", table_name="price_alerts")
    op.drop_constraint("ck_price_alert_drop_pct_range", "price_alerts", type_="check")
    op.drop_column("price_alerts", "updated_at")
    op.drop_column("price_alerts", "trigger_count")
    op.drop_column("price_alerts", "alert_status")
    op.drop_column("price_alerts", "last_triggered_price")
    op.drop_column("price_alerts", "last_evaluated_at")
    op.drop_column("price_alerts", "last_evaluated_price")
    op.drop_column("price_alerts", "baseline_price")
    op.drop_column("price_alerts", "target_drop_percent")
    op.drop_column("price_alerts", "store_id")
    op.drop_column("price_alerts", "guest_session_id")
    op.alter_column("price_alerts", "user_id", existing_type=sa.Integer(), nullable=False)

    op.drop_constraint("uq_wishlist_guest_product", "wishlists", type_="unique")
    op.drop_index("ix_wishlist_guest_created", table_name="wishlists")
    op.drop_index("ix_wishlists_guest_session_id", table_name="wishlists")
    op.drop_column("wishlists", "guest_session_id")
    op.alter_column("wishlists", "user_id", existing_type=sa.Integer(), nullable=False)
