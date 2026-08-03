from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, Float,
    ForeignKey, Text, Enum as SAEnum, BigInteger, Numeric
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from core.database import Base
import enum


class UserRole(str, enum.Enum):
    user = "user"
    admin = "admin"


class PlanType(str, enum.Enum):
    free = "free"
    basic = "basic"
    premium = "premium"


class ContentType(str, enum.Enum):
    movie = "movie"
    series = "series"
    music = "music"


class ContentStatus(str, enum.Enum):
    active = "active"
    disabled = "disabled"


class AuditAction(str, enum.Enum):
    subscription_upgrade = "subscription_upgrade"
    subscription_downgrade = "subscription_downgrade"
    subscription_pause = "subscription_pause"
    subscription_resume = "subscription_resume"
    subscription_cancel = "subscription_cancel"
    credit_applied = "credit_applied"
    discount_applied = "discount_applied"
    user_activated = "user_activated"
    user_deactivated = "user_deactivated"
    content_disabled = "content_disabled"
    content_enabled = "content_enabled"
    user_promoted = "user_promoted"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    full_name = Column(String(200))
    hashed_password = Column(String(255), nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.user)
    is_active = Column(Boolean, default=True)
    avatar_url = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    subscription = relationship("Subscription", back_populates="user", uselist=False)
    api_keys = relationship("ApiKey", back_populates="user")
    watch_history = relationship("WatchHistory", back_populates="user")
    favorites = relationship("Favorite", back_populates="user")
    credits = relationship("UserCredit", back_populates="user", foreign_keys="UserCredit.user_id")


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    plan = Column(SAEnum(PlanType), default=PlanType.free)
    is_active = Column(Boolean, default=True)
    is_paused = Column(Boolean, default=False)
    paused_at = Column(DateTime(timezone=True), nullable=True)
    started_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    discount_percent = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="subscription")


class UserCredit(Base):
    __tablename__ = "user_credits"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Numeric(10, 2), nullable=False)
    reason = Column(String(500))
    applied_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="credits", foreign_keys=[user_id])


class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    admin_email = Column(String(255), nullable=False)
    action = Column(SAEnum(AuditAction), nullable=False)
    affected_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    affected_user_email = Column(String(255), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    key_prefix = Column(String(20), nullable=False)
    hashed_key = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(100), default="Default Key")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=True)
    last_used_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="api_keys")


class Content(Base):
    __tablename__ = "content"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(300), nullable=False)
    description = Column(Text)
    content_type = Column(SAEnum(ContentType), nullable=False)
    status = Column(SAEnum(ContentStatus), default=ContentStatus.active)
    file_path = Column(String(500), nullable=False)
    thumbnail_path = Column(String(500), nullable=True)
    duration_seconds = Column(Integer, default=0)
    file_size_bytes = Column(BigInteger, default=0)
    genre = Column(String(100))
    artist = Column(String(200), nullable=True)
    director = Column(String(200), nullable=True)
    release_year = Column(Integer, nullable=True)
    required_plan = Column(SAEnum(PlanType), default=PlanType.free)
    view_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    uploaded_by = Column(Integer, ForeignKey("users.id"))

    watch_history = relationship("WatchHistory", back_populates="content")
    favorites = relationship("Favorite", back_populates="content")


class WatchHistory(Base):
    __tablename__ = "watch_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    watched_at = Column(DateTime(timezone=True), server_default=func.now())
    progress_seconds = Column(Integer, default=0)
    completed = Column(Boolean, default=False)

    user = relationship("User", back_populates="watch_history")
    content = relationship("Content", back_populates="watch_history")


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content_id = Column(Integer, ForeignKey("content.id"), nullable=False)
    added_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="favorites")
    content = relationship("Content", back_populates="favorites")
