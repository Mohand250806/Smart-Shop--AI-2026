"""Add Phase 8 Review Intelligence & YouTube caching columns to products, reviews, and review_videos

Revision ID: 0003_review_intel_yt
Revises: 0002_guest_chat_price_src
Create Date: 2026-11-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_review_intel_yt"
down_revision: Union[str, None] = "0002_guest_chat_price_src"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


JSONType = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    # Product-level review intelligence cache fields
    op.add_column("products", sa.Column("review_analysis_json", JSONType, nullable=True))
    op.add_column("products", sa.Column("review_analysis_fingerprint", sa.String(length=64), nullable=True))
    op.add_column("products", sa.Column("review_analysis_version", sa.String(length=32), nullable=True))
    op.add_column("products", sa.Column("review_analyzed_at", sa.DateTime(timezone=True), nullable=True))

    # Review relationships, deduplication, provenance & sentiment tracking fields
    op.add_column(
        "reviews",
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    op.add_column(
        "reviews",
        sa.Column(
            "product_price_id",
            sa.Integer(),
            sa.ForeignKey("product_prices.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.alter_column("reviews", "author_name", existing_type=sa.String(length=120), nullable=True)
    op.alter_column("reviews", "rating", existing_type=sa.Float(), nullable=True)
    op.drop_constraint("ck_reviews_rating_range", "reviews", type_="check")
    op.create_check_constraint(
        "ck_reviews_rating_range",
        "reviews",
        "rating IS NULL OR (rating >= 0 AND rating <= 5)",
    )
    op.add_column("reviews", sa.Column("external_review_id", sa.String(length=128), nullable=True))
    op.add_column("reviews", sa.Column("content_hash", sa.String(length=64), nullable=True))
    op.add_column("reviews", sa.Column("is_verified_purchase", sa.Boolean(), nullable=True))
    op.add_column(
        "reviews",
        sa.Column("collected_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.add_column(
        "reviews",
        sa.Column("analysis_status", sa.String(length=24), nullable=False, server_default="pending"),
    )
    op.add_column("reviews", sa.Column("analysis_version", sa.String(length=32), nullable=True))
    op.add_column("reviews", sa.Column("sentiment_model", sa.String(length=80), nullable=True))
    op.add_column("reviews", sa.Column("analysis_summary_json", JSONType, nullable=True))
    op.add_column("reviews", sa.Column("analyzed_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_reviews_content_hash", "reviews", ["content_hash"])
    op.create_unique_constraint(
        "uq_reviews_product_content_hash",
        "reviews",
        ["product_id", "content_hash"],
    )

    # YouTube ReviewVideo metadata, cache & transcript analysis fields
    op.add_column("review_videos", sa.Column("description", sa.Text(), nullable=True))
    op.add_column("review_videos", sa.Column("view_count", sa.BigInteger(), nullable=True))
    op.add_column("review_videos", sa.Column("like_count", sa.BigInteger(), nullable=True))
    op.add_column("review_videos", sa.Column("duration_iso", sa.String(length=32), nullable=True))
    op.add_column("review_videos", sa.Column("search_query_used", sa.String(length=200), nullable=True))
    op.add_column("review_videos", sa.Column("transcript_analysis_json", JSONType, nullable=True))
    op.add_column(
        "review_videos",
        sa.Column("last_fetched_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_column("review_videos", "last_fetched_at")
    op.drop_column("review_videos", "transcript_analysis_json")
    op.drop_column("review_videos", "search_query_used")
    op.drop_column("review_videos", "duration_iso")
    op.drop_column("review_videos", "like_count")
    op.drop_column("review_videos", "view_count")
    op.drop_column("review_videos", "description")

    op.drop_constraint("uq_reviews_product_content_hash", "reviews", type_="unique")
    op.drop_index("ix_reviews_content_hash", table_name="reviews")
    op.drop_column("reviews", "analyzed_at")
    op.drop_column("reviews", "analysis_summary_json")
    op.drop_column("reviews", "sentiment_model")
    op.drop_column("reviews", "analysis_version")
    op.drop_column("reviews", "analysis_status")
    op.drop_column("reviews", "collected_at")
    op.drop_column("reviews", "is_verified_purchase")
    op.drop_column("reviews", "content_hash")
    op.drop_column("reviews", "external_review_id")
    op.drop_constraint("ck_reviews_rating_range", "reviews", type_="check")
    op.create_check_constraint(
        "ck_reviews_rating_range",
        "reviews",
        "rating >= 0 AND rating <= 5",
    )
    op.alter_column("reviews", "rating", existing_type=sa.Float(), nullable=False)
    op.alter_column("reviews", "author_name", existing_type=sa.String(length=120), nullable=False)
    op.drop_column("reviews", "product_price_id")
    op.drop_column("reviews", "user_id")

    op.drop_column("products", "review_analyzed_at")
    op.drop_column("products", "review_analysis_version")
    op.drop_column("products", "review_analysis_fingerprint")
    op.drop_column("products", "review_analysis_json")
