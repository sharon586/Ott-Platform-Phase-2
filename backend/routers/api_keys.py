from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from core.database import get_db
from core.deps import get_current_user
from core.security import generate_api_key
from core.config import settings
from models.models import User, ApiKey
from schemas.schemas import ApiKeyCreate, ApiKeyOut, ApiKeyCreated, MessageResponse
from typing import List

router = APIRouter(prefix="/api-keys", tags=["API Keys"])


@router.post("/generate", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
def generate_key(
    body: ApiKeyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Limit to 5 active keys per user
    active_count = db.query(ApiKey).filter(
        ApiKey.user_id == current_user.id,
        ApiKey.is_active == True
    ).count()
    if active_count >= 5:
        raise HTTPException(status_code=400, detail="Maximum 5 active API keys allowed")

    raw_key, hashed_key = generate_api_key()
    key_prefix = raw_key[:12]  # show "ott_XXXXXXXX" prefix

    expires_at = datetime.utcnow() + timedelta(days=settings.API_KEY_EXPIRE_DAYS)

    key_obj = ApiKey(
        user_id=current_user.id,
        key_prefix=key_prefix,
        hashed_key=hashed_key,
        name=body.name or "Default Key",
        expires_at=expires_at,
    )
    db.add(key_obj)
    db.commit()
    db.refresh(key_obj)

    return ApiKeyCreated(
        id=key_obj.id,
        key_prefix=key_obj.key_prefix,
        name=key_obj.name,
        is_active=key_obj.is_active,
        created_at=key_obj.created_at,
        expires_at=key_obj.expires_at,
        last_used_at=key_obj.last_used_at,
        raw_key=raw_key,
    )


@router.get("/", response_model=List[ApiKeyOut])
def list_my_keys(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(ApiKey).filter(ApiKey.user_id == current_user.id).all()


@router.delete("/{key_id}", response_model=MessageResponse)
def revoke_key(
    key_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    key_obj = db.query(ApiKey).filter(
        ApiKey.id == key_id,
        ApiKey.user_id == current_user.id
    ).first()
    if not key_obj:
        raise HTTPException(status_code=404, detail="API key not found")
    key_obj.is_active = False
    db.commit()
    return MessageResponse(message="API key revoked successfully")
