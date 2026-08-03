from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
from models.models import PlanType, ContentType, ContentStatus, UserRole
import re


# ── Auth ──────────────────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    username: str
    full_name: Optional[str] = None
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Password must contain an uppercase letter")
        if not re.search(r"[0-9]", v):
            raise ValueError("Password must contain a digit")
        return v

    @field_validator("username")
    @classmethod
    def username_valid(cls, v):
        if not re.match(r"^[a-zA-Z0-9_]{3,30}$", v):
            raise ValueError("Username must be 3-30 alphanumeric characters or underscores")
        return v


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenRefresh(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    role: UserRole
    is_active: bool
    avatar_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None


# ── Subscription ──────────────────────────────────────────────────────────────

class SubscriptionOut(BaseModel):
    id: int
    plan: PlanType
    is_active: bool
    started_at: datetime
    expires_at: Optional[datetime]

    class Config:
        from_attributes = True


class SubscribeRequest(BaseModel):
    plan: PlanType
    duration_days: int = 30


# ── API Key ───────────────────────────────────────────────────────────────────

class ApiKeyCreate(BaseModel):
    name: Optional[str] = "Default Key"


class ApiKeyOut(BaseModel):
    id: int
    key_prefix: str
    name: str
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]
    last_used_at: Optional[datetime]

    class Config:
        from_attributes = True


class ApiKeyCreated(ApiKeyOut):
    raw_key: str  # only returned once on creation


# ── Content ───────────────────────────────────────────────────────────────────

class ContentOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    content_type: ContentType
    status: ContentStatus
    thumbnail_path: Optional[str]
    duration_seconds: int
    genre: Optional[str]
    artist: Optional[str]
    director: Optional[str]
    release_year: Optional[int]
    required_plan: PlanType
    view_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class ContentCreate(BaseModel):
    title: str
    description: Optional[str] = None
    content_type: ContentType
    genre: Optional[str] = None
    artist: Optional[str] = None
    director: Optional[str] = None
    release_year: Optional[int] = None
    required_plan: PlanType = PlanType.free
    duration_seconds: int = 0


class ContentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[ContentStatus] = None
    genre: Optional[str] = None
    required_plan: Optional[PlanType] = None


# ── Watch History ─────────────────────────────────────────────────────────────

class WatchHistoryOut(BaseModel):
    id: int
    content_id: int
    watched_at: datetime
    progress_seconds: int
    completed: bool
    content: Optional[ContentOut] = None

    class Config:
        from_attributes = True


class WatchProgressUpdate(BaseModel):
    content_id: int
    progress_seconds: int
    completed: bool = False


# ── Favorite ──────────────────────────────────────────────────────────────────

class FavoriteOut(BaseModel):
    id: int
    content_id: int
    added_at: datetime
    content: Optional[ContentOut] = None

    class Config:
        from_attributes = True


# ── Generic ───────────────────────────────────────────────────────────────────

class MessageResponse(BaseModel):
    message: str

class ErrorResponse(BaseModel):
    detail: str


# ── Admin Enhanced ────────────────────────────────────────────────────────────

class ForceSubscriptionRequest(BaseModel):
    plan: str
    duration_days: int = 30
    reason: Optional[str] = None

class DiscountRequest(BaseModel):
    discount_percent: float
    reason: Optional[str] = None

class CreditRequest(BaseModel):
    amount: float
    reason: Optional[str] = None
