from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from core.database import get_db
from core.deps import get_current_user
from models.models import User, Subscription, PlanType
from schemas.schemas import SubscriptionOut, SubscribeRequest, MessageResponse

router = APIRouter(prefix="/subscription", tags=["Subscription"])

PLAN_HIERARCHY = {PlanType.free: 0, PlanType.basic: 1, PlanType.premium: 2}

PLAN_DETAILS = {
    PlanType.free: {
        "name": "Free",
        "price": 0,
        "features": ["Access to free content", "SD quality", "With ads"],
    },
    PlanType.basic: {
        "name": "Basic",
        "price": 9.99,
        "features": ["All free content", "HD quality", "No ads", "Basic & free content"],
    },
    PlanType.premium: {
        "name": "Premium",
        "price": 19.99,
        "features": ["All content", "4K Ultra HD", "No ads", "Offline download", "Multiple screens"],
    },
}


@router.get("/plans")
def list_plans():
    return PLAN_DETAILS


@router.get("/my", response_model=SubscriptionOut)
def get_my_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sub = db.query(Subscription).filter(Subscription.user_id == current_user.id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="No subscription found")
    return sub


@router.post("/subscribe", response_model=SubscriptionOut)
def subscribe(
    body: SubscribeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sub = db.query(Subscription).filter(Subscription.user_id == current_user.id).first()
    now = datetime.utcnow()

    if sub:
        sub.plan = body.plan
        sub.is_active = True
        sub.started_at = now
        sub.expires_at = now + timedelta(days=body.duration_days) if body.plan != PlanType.free else None
    else:
        sub = Subscription(
            user_id=current_user.id,
            plan=body.plan,
            is_active=True,
            started_at=now,
            expires_at=now + timedelta(days=body.duration_days) if body.plan != PlanType.free else None,
        )
        db.add(sub)

    db.commit()
    db.refresh(sub)
    return sub


@router.post("/cancel", response_model=MessageResponse)
def cancel_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sub = db.query(Subscription).filter(Subscription.user_id == current_user.id).first()
    if not sub:
        raise HTTPException(status_code=404, detail="No subscription found")
    sub.plan = PlanType.free
    sub.expires_at = None
    db.commit()
    return MessageResponse(message="Subscription downgraded to free plan")
