from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime, timedelta
from core.database import get_db
from core.deps import get_current_admin
from models.models import (
    User, Content, Subscription, ApiKey, WatchHistory,
    UserRole, PlanType, AdminAuditLog, AuditAction, UserCredit
)
from schemas.schemas import UserOut, ContentOut, MessageResponse
from pydantic import BaseModel

router = APIRouter(prefix="/admin", tags=["Admin"])

PLAN_PRICES = {PlanType.free: 0, PlanType.basic: 829, PlanType.premium: 1659}
PLAN_RANK = {PlanType.free: 0, PlanType.basic: 1, PlanType.premium: 2}


def log_audit(db, admin: User, action: AuditAction, affected_user: User = None, details: str = None):
    log = AdminAuditLog(
        admin_id=admin.id,
        admin_email=admin.email,
        action=action,
        affected_user_id=affected_user.id if affected_user else None,
        affected_user_email=affected_user.email if affected_user else None,
        details=details,
    )
    db.add(log)
    db.commit()


# ── Schemas ────────────────────────────────────────────────────────────────────
class ForceSubscriptionRequest(BaseModel):
    plan: PlanType
    duration_days: int = 30
    reason: Optional[str] = None

class DiscountRequest(BaseModel):
    discount_percent: float
    reason: Optional[str] = None

class CreditRequest(BaseModel):
    amount: float
    reason: Optional[str] = None

class AuditLogOut(BaseModel):
    id: int
    admin_email: str
    action: str
    affected_user_email: Optional[str]
    details: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True

class CreditOut(BaseModel):
    id: int
    amount: float
    reason: Optional[str]
    created_at: datetime
    class Config:
        from_attributes = True


# ── Stats ──────────────────────────────────────────────────────────────────────
@router.get("/stats")
def get_stats(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    from models.models import ContentType
    total_users = db.query(User).count()
    premium = db.query(Subscription).filter(Subscription.plan == PlanType.premium, Subscription.is_active == True).count()
    basic = db.query(Subscription).filter(Subscription.plan == PlanType.basic, Subscription.is_active == True).count()
    free = db.query(Subscription).filter(Subscription.plan == PlanType.free).count()
    paused = db.query(Subscription).filter(Subscription.is_paused == True).count()
    monthly_revenue = (premium * PLAN_PRICES[PlanType.premium]) + (basic * PLAN_PRICES[PlanType.basic])
    return {
        "total_users": total_users,
        "total_content": db.query(Content).count(),
        "active_subscriptions": db.query(Subscription).filter(Subscription.is_active == True).count(),
        "premium_users": premium,
        "basic_users": basic,
        "free_users": free,
        "paused_subscriptions": paused,
        "total_videos": db.query(Content).filter(Content.content_type != ContentType.music).count(),
        "total_music": db.query(Content).filter(Content.content_type == ContentType.music).count(),
        "total_views": db.query(WatchHistory).count(),
        "monthly_revenue_inr": monthly_revenue,
    }


# ── Users ──────────────────────────────────────────────────────────────────────
@router.get("/users", response_model=List[UserOut])
def list_users(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    return db.query(User).offset(skip).limit(limit).all()


@router.post("/users/{user_id}/toggle-active", response_model=MessageResponse)
def toggle_user_active(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if user.id == admin.id:
        raise HTTPException(400, "Cannot deactivate yourself")
    user.is_active = not user.is_active
    action = AuditAction.user_activated if user.is_active else AuditAction.user_deactivated
    db.commit()
    log_audit(db, admin, action, user, f"User {'activated' if user.is_active else 'deactivated'}")
    return MessageResponse(message=f"User {'activated' if user.is_active else 'deactivated'}")


@router.post("/users/{user_id}/make-admin", response_model=MessageResponse)
def make_admin(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    user.role = UserRole.admin
    db.commit()
    log_audit(db, admin, AuditAction.user_promoted, user, "Promoted to admin")
    return MessageResponse(message="User promoted to admin")


# ── Subscription Controls ──────────────────────────────────────────────────────
@router.post("/users/{user_id}/subscription/force", response_model=MessageResponse)
def force_subscription(
    user_id: int,
    body: ForceSubscriptionRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")

    sub = db.query(Subscription).filter(Subscription.user_id == user_id).first()
    old_plan = sub.plan if sub else PlanType.free
    now = datetime.utcnow()

    if sub:
        sub.plan = body.plan
        sub.is_active = True
        sub.is_paused = False
        sub.started_at = now
        sub.expires_at = now + timedelta(days=body.duration_days) if body.plan != PlanType.free else None
    else:
        sub = Subscription(
            user_id=user_id, plan=body.plan, is_active=True,
            started_at=now,
            expires_at=now + timedelta(days=body.duration_days) if body.plan != PlanType.free else None,
        )
        db.add(sub)
    db.commit()

    action = AuditAction.subscription_upgrade if PLAN_RANK[body.plan] > PLAN_RANK[old_plan] else AuditAction.subscription_downgrade
    log_audit(db, admin, action, user, f"Plan changed from {old_plan} to {body.plan}. Reason: {body.reason or 'N/A'}")
    return MessageResponse(message=f"Subscription updated to {body.plan} for {body.duration_days} days")


@router.post("/users/{user_id}/subscription/pause", response_model=MessageResponse)
def pause_subscription(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    sub = db.query(Subscription).filter(Subscription.user_id == user_id).first()
    if not sub or not sub.is_active:
        raise HTTPException(400, "No active subscription to pause")
    if sub.is_paused:
        raise HTTPException(400, "Subscription already paused")
    sub.is_paused = True
    sub.paused_at = datetime.utcnow()
    db.commit()
    log_audit(db, admin, AuditAction.subscription_pause, user, f"Subscription paused on {datetime.utcnow().date()}")
    return MessageResponse(message="Subscription paused successfully")


@router.post("/users/{user_id}/subscription/resume", response_model=MessageResponse)
def resume_subscription(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    sub = db.query(Subscription).filter(Subscription.user_id == user_id).first()
    if not sub:
        raise HTTPException(400, "No subscription found")
    if not sub.is_paused:
        raise HTTPException(400, "Subscription is not paused")

    # Extend expiry by time paused
    if sub.paused_at and sub.expires_at:
        paused_duration = datetime.utcnow() - sub.paused_at
        sub.expires_at = sub.expires_at + paused_duration

    sub.is_paused = False
    sub.paused_at = None
    db.commit()
    log_audit(db, admin, AuditAction.subscription_resume, user, "Subscription resumed")
    return MessageResponse(message="Subscription resumed successfully")


@router.post("/users/{user_id}/subscription/discount", response_model=MessageResponse)
def apply_discount(
    user_id: int,
    body: DiscountRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    if not (0 <= body.discount_percent <= 100):
        raise HTTPException(400, "Discount must be between 0 and 100")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    sub = db.query(Subscription).filter(Subscription.user_id == user_id).first()
    if not sub:
        raise HTTPException(400, "No subscription found")
    sub.discount_percent = body.discount_percent
    db.commit()
    log_audit(db, admin, AuditAction.discount_applied, user, f"{body.discount_percent}% discount. Reason: {body.reason or 'N/A'}")
    return MessageResponse(message=f"{body.discount_percent}% discount applied")


@router.post("/users/{user_id}/credits", response_model=MessageResponse)
def apply_credit(
    user_id: int,
    body: CreditRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    credit = UserCredit(user_id=user_id, amount=body.amount, reason=body.reason, applied_by=admin.id)
    db.add(credit)
    db.commit()
    log_audit(db, admin, AuditAction.credit_applied, user, f"₹{body.amount} credit. Reason: {body.reason or 'N/A'}")
    return MessageResponse(message=f"₹{body.amount} credit applied to user account")


@router.get("/users/{user_id}/credits", response_model=List[CreditOut])
def get_user_credits(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    return db.query(UserCredit).filter(UserCredit.user_id == user_id).order_by(UserCredit.created_at.desc()).all()


@router.get("/users/{user_id}/subscription")
def get_user_subscription(user_id: int, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    sub = db.query(Subscription).filter(Subscription.user_id == user_id).first()
    credits = db.query(UserCredit).filter(UserCredit.user_id == user_id).all()
    total_credits = sum(float(c.amount) for c in credits)
    if not sub:
        return {"plan": "free", "is_active": False, "is_paused": False, "expires_at": None, "discount_percent": 0, "total_credits": total_credits}
    return {
        "plan": sub.plan,
        "is_active": sub.is_active,
        "is_paused": sub.is_paused,
        "started_at": sub.started_at,
        "expires_at": sub.expires_at,
        "discount_percent": sub.discount_percent,
        "total_credits": total_credits,
        "paused_at": sub.paused_at,
    }


# ── Audit Log ──────────────────────────────────────────────────────────────────
@router.get("/audit-logs", response_model=List[AuditLogOut])
def get_audit_logs(
    skip: int = 0,
    limit: int = 100,
    action: Optional[str] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    q = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc())
    if action:
        q = q.filter(AdminAuditLog.action == action)
    return q.offset(skip).limit(limit).all()


# ── Content ────────────────────────────────────────────────────────────────────
@router.get("/content", response_model=List[ContentOut])
def list_all_content(skip: int = 0, limit: int = 100, db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    return db.query(Content).offset(skip).limit(limit).all()


# ── Reports ────────────────────────────────────────────────────────────────────
@router.get("/reports/revenue")
def revenue_report(
    month: Optional[int] = None,
    year: Optional[int] = None,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    now = datetime.utcnow()
    month = month or now.month
    year = year or now.year

    premium_count = db.query(Subscription).filter(
        Subscription.plan == PlanType.premium, Subscription.is_active == True).count()
    basic_count = db.query(Subscription).filter(
        Subscription.plan == PlanType.basic, Subscription.is_active == True).count()
    free_count = db.query(Subscription).filter(Subscription.plan == PlanType.free).count()

    premium_rev = premium_count * PLAN_PRICES[PlanType.premium]
    basic_rev = basic_count * PLAN_PRICES[PlanType.basic]
    total_rev = premium_rev + basic_rev

    credits_total = db.query(func.sum(UserCredit.amount)).scalar() or 0

    return {
        "month": month,
        "year": year,
        "plan_distribution": {
            "premium": {"count": premium_count, "revenue_inr": premium_rev},
            "basic": {"count": basic_count, "revenue_inr": basic_rev},
            "free": {"count": free_count, "revenue_inr": 0},
        },
        "total_revenue_inr": total_rev,
        "total_credits_issued_inr": float(credits_total),
        "net_revenue_inr": total_rev - float(credits_total),
        "active_subscriptions": premium_count + basic_count,
        "cancelled_subscriptions": db.query(Subscription).filter(Subscription.is_active == False).count(),
        "paused_subscriptions": db.query(Subscription).filter(Subscription.is_paused == True).count(),
        "generated_at": now.isoformat(),
    }


@router.get("/reports/subscriptions")
def subscription_report(db: Session = Depends(get_db), admin: User = Depends(get_current_admin)):
    total = db.query(Subscription).count()
    active = db.query(Subscription).filter(Subscription.is_active == True, Subscription.is_paused == False).count()
    paused = db.query(Subscription).filter(Subscription.is_paused == True).count()
    cancelled = db.query(Subscription).filter(Subscription.is_active == False).count()
    premium = db.query(Subscription).filter(Subscription.plan == PlanType.premium).count()
    basic = db.query(Subscription).filter(Subscription.plan == PlanType.basic).count()
    free = db.query(Subscription).filter(Subscription.plan == PlanType.free).count()

    return {
        "total": total,
        "active": active,
        "paused": paused,
        "cancelled": cancelled,
        "by_plan": {"premium": premium, "basic": basic, "free": free},
        "generated_at": datetime.utcnow().isoformat(),
    }
