"""Product, Price, PriceHistory, Review, ReviewVideo, Offer, and RefurbishedProduct ORM models."""

from datetime import datetime, timezone
from typing import Optional
from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


JSONType = JSON().with_variant(JSONB(), "postgresql")


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("rating IS NULL OR (rating >= 0 AND rating <= 5)", name="ck_products_rating_range"),
        CheckConstraint("review_count >= 0", name="ck_products_review_count_non_neg"),
        Index("ix_products_cat_brand", "category", "brand"),
        Index("ix_products_source_ext", "source_provider", "external_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    external_id: Mapped[Optional[str]] = mapped_column(String(180), nullable=True, index=True)
    source_provider: Mapped[str] = mapped_column(String(40), default="database", nullable=False)
    title: Mapped[str] = mapped_column(String(300), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    brand: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    specs_json: Mapped[dict] = mapped_column(JSONType, default=dict, nullable=False)
    rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_reference_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    review_analysis_json: Mapped[Optional[dict]] = mapped_column(JSONType, nullable=True)
    review_analysis_fingerprint: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    review_analysis_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    review_analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    prices = relationship("ProductPrice", back_populates="product", cascade="all, delete-orphan")
    price_history = relationship("PriceHistory", back_populates="product", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="product", cascade="all, delete-orphan")
    review_videos = relationship("ReviewVideo", back_populates="product", cascade="all, delete-orphan")
    offers = relationship("Offer", back_populates="product")
    refurbished_listings = relationship(
        "RefurbishedProduct", back_populates="product", cascade="all, delete-orphan"
    )
    wishlists = relationship("Wishlist", back_populates="product", cascade="all, delete-orphan")
    price_alerts = relationship("PriceAlert", back_populates="product", cascade="all, delete-orphan")


class ProductPrice(Base):
    __tablename__ = "product_prices"
    __table_args__ = (
        UniqueConstraint("product_id", "store_id", name="uq_product_store_price"),
        CheckConstraint("current_price >= 0", name="ck_product_prices_current_non_neg"),
        CheckConstraint(
            "original_price IS NULL OR original_price >= 0", name="ck_product_prices_orig_non_neg"
        ),
        CheckConstraint(
            "rating IS NULL OR (rating >= 0 AND rating <= 5)", name="ck_product_prices_rating_range"
        ),
        Index("ix_product_prices_product_current", "product_id", "current_price"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), nullable=False)
    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    original_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    discount_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    delivery_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    availability: Mapped[str] = mapped_column(String(60), default="In Stock", nullable=False)
    product_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="prices")
    store = relationship("Store", back_populates="product_prices")


class PriceHistory(Base):
    __tablename__ = "price_history"
    __table_args__ = (
        CheckConstraint("price >= 0", name="ck_price_history_non_neg"),
        Index("ix_price_history_prod_time", "product_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    store_id: Mapped[int] = mapped_column(ForeignKey("stores.id", ondelete="CASCADE"), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    original_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    source_provider: Mapped[str] = mapped_column(String(40), default="database", nullable=False)
    is_reference_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="price_history")
    store = relationship("Store", back_populates="price_history")


class Review(Base):
    __tablename__ = "reviews"
    __table_args__ = (
        CheckConstraint("rating IS NULL OR (rating >= 0 AND rating <= 5)", name="ck_reviews_rating_range"),
        CheckConstraint(
            "sentiment_score >= 0 AND sentiment_score <= 1", name="ck_reviews_sentiment_range"
        ),
        UniqueConstraint("product_id", "content_hash", name="uq_reviews_product_content_hash"),
        Index("ix_reviews_product_sentiment", "product_id", "sentiment_label"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    store_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stores.id", ondelete="SET NULL"), nullable=True
    )
    user_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    product_price_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("product_prices.id", ondelete="SET NULL"), nullable=True
    )
    author_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    title: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sentiment_label: Mapped[str] = mapped_column(String(20), default="Unknown", nullable=False)
    sentiment_score: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    source_provider: Mapped[str] = mapped_column(String(40), default="database", nullable=False)
    source_url: Mapped[Optional[str]] = mapped_column(String(1024), nullable=True)
    external_review_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    is_verified_purchase: Mapped[Optional[bool]] = mapped_column(Boolean, nullable=True, default=None)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    analysis_status: Mapped[str] = mapped_column(String(24), default="pending", nullable=False)
    analysis_version: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    sentiment_model: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    analysis_summary_json: Mapped[Optional[dict]] = mapped_column(JSONType, nullable=True)
    analyzed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="reviews")
    store = relationship("Store")
    user = relationship("User")
    product_price = relationship("ProductPrice")


class ReviewVideo(Base):
    __tablename__ = "review_videos"
    __table_args__ = (
        UniqueConstraint("product_id", "youtube_video_id", name="uq_product_youtube_video"),
        Index("ix_review_videos_product", "product_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    youtube_video_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    channel_name: Mapped[str] = mapped_column(String(160), nullable=False)
    thumbnail_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    video_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    published_at: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    view_count: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    like_count: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    duration_iso: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    search_query_used: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    transcript_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    transcript_analysis_json: Mapped[Optional[dict]] = mapped_column(JSONType, nullable=True)
    transcript_available: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="review_videos")


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (
        UniqueConstraint("offer_hash", name="uq_offers_offer_hash"),
        Index("ix_offers_event_verified", "event_name", "is_verified"),
        Index("ix_offers_category_discount", "category", "discount_percent"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    store_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stores.id", ondelete="SET NULL"), nullable=True
    )
    product_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("products.id", ondelete="SET NULL"), nullable=True
    )
    product_name: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    retailer_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    event_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    coupon_code: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    coupon_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    discount_text: Mapped[str] = mapped_column(String(120), nullable=False)
    original_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    offer_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    discount_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    min_spend: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    valid_from: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    offer_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    offer_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    source_provider: Mapped[str] = mapped_column(String(40), default="database", nullable=False)
    is_reference_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    store = relationship("Store", back_populates="offers")
    product = relationship("Product", back_populates="offers")


class RefurbishedProduct(Base):
    __tablename__ = "refurbished_products"
    __table_args__ = (
        CheckConstraint("refurbished_price > 0", name="ck_refurbished_price_positive"),
        Index("ix_refurbished_product", "product_id", "refurbished_price"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=True
    )
    store_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("stores.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(300), nullable=False)
    brand: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    seller_name: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    condition_type: Mapped[str] = mapped_column(String(40), default="Refurbished", nullable=False)
    condition_grade: Mapped[str] = mapped_column(String(60), nullable=False)
    condition_details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    warranty_info: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    return_policy: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    refurbished_price: Mapped[float] = mapped_column(Float, nullable=False)
    new_reference_price: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    savings_percent: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    availability: Mapped[str] = mapped_column(String(60), default="In Stock", nullable=False)
    product_url: Mapped[str] = mapped_column(String(1024), nullable=False)
    source_provider: Mapped[str] = mapped_column(String(40), default="database", nullable=False)
    is_reference_seed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_verified_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    product = relationship("Product", back_populates="refurbished_listings")
    store = relationship("Store", back_populates="refurbished_products")
