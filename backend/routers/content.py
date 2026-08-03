from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import os, shutil, uuid
from core.database import get_db
from core.deps import get_current_user, get_current_admin
from core.config import settings
from models.models import User, Content, ContentType, ContentStatus, PlanType, Subscription
from schemas.schemas import ContentOut, ContentCreate, ContentUpdate, MessageResponse
from datetime import datetime

router = APIRouter(prefix="/content", tags=["Content"])

ALLOWED_VIDEO = {".mp4", ".mkv", ".webm", ".mov"}
ALLOWED_AUDIO = {".mp3", ".wav", ".flac", ".ogg", ".m4a"}
ALLOWED_IMAGE = {".jpg", ".jpeg", ".png", ".webp"}


def _check_subscription(user: User, required_plan: PlanType, db: Session):
    plan_rank = {PlanType.free: 0, PlanType.basic: 1, PlanType.premium: 2}
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    user_plan = PlanType.free

    if sub and sub.is_active:
        if sub.expires_at is None or sub.expires_at > datetime.utcnow():
            user_plan = sub.plan
        else:
            sub.is_active = False
            db.commit()

    if plan_rank[user_plan] < plan_rank[required_plan]:
        raise HTTPException(
            status_code=403,
            detail=f"This content requires a {required_plan.value} plan. Please upgrade.",
        )


@router.get("/", response_model=List[ContentOut])
def list_content(
    content_type: Optional[ContentType] = None,
    genre: Optional[str] = None,
    required_plan: Optional[PlanType] = None,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Content).filter(Content.status == ContentStatus.active)
    if content_type:
        q = q.filter(Content.content_type == content_type)
    if genre:
        q = q.filter(Content.genre.ilike(f"%{genre}%"))
    if required_plan:
        q = q.filter(Content.required_plan == required_plan)
    return q.offset(skip).limit(limit).all()


@router.get("/{content_id}", response_model=ContentOut)
def get_content(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(Content).filter(Content.id == content_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")
    return item


# ── Admin: Upload ──────────────────────────────────────────────────────────────

@router.post("/upload", response_model=ContentOut, status_code=201)
async def upload_content(
    title: str = Form(...),
    description: str = Form(""),
    content_type: ContentType = Form(...),
    genre: str = Form(""),
    artist: str = Form(""),
    director: str = Form(""),
    release_year: Optional[int] = Form(None),
    required_plan: PlanType = Form(PlanType.free),
    duration_seconds: int = Form(0),
    media_file: UploadFile = File(...),
    thumbnail: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    ext = os.path.splitext(media_file.filename)[1].lower()

    if content_type == ContentType.music:
        if ext not in ALLOWED_AUDIO:
            raise HTTPException(400, f"Invalid audio format. Allowed: {ALLOWED_AUDIO}")
        folder = "music"
    else:
        if ext not in ALLOWED_VIDEO:
            raise HTTPException(400, f"Invalid video format. Allowed: {ALLOWED_VIDEO}")
        folder = "videos"

    media_dir = os.path.join(settings.MEDIA_BASE_PATH, folder)
    os.makedirs(media_dir, exist_ok=True)

    filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(media_dir, filename)

    with open(file_path, "wb") as f:
        shutil.copyfileobj(media_file.file, f)

    file_size = os.path.getsize(file_path)

    # Thumbnail
    thumb_path = None
    if thumbnail:
        thumb_ext = os.path.splitext(thumbnail.filename)[1].lower()
        if thumb_ext in ALLOWED_IMAGE:
            thumb_dir = os.path.join(settings.MEDIA_BASE_PATH, "thumbnails")
            os.makedirs(thumb_dir, exist_ok=True)
            thumb_name = f"{uuid.uuid4()}{thumb_ext}"
            thumb_path = os.path.join(thumb_dir, thumb_name)
            with open(thumb_path, "wb") as f:
                shutil.copyfileobj(thumbnail.file, f)

    content = Content(
        title=title,
        description=description,
        content_type=content_type,
        file_path=file_path,
        thumbnail_path=thumb_path,
        file_size_bytes=file_size,
        duration_seconds=duration_seconds,
        genre=genre or None,
        artist=artist or None,
        director=director or None,
        release_year=release_year,
        required_plan=required_plan,
        uploaded_by=admin.id,
    )
    db.add(content)
    db.commit()
    db.refresh(content)
    return content


@router.put("/{content_id}", response_model=ContentOut)
def update_content(
    content_id: int,
    data: ContentUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    item = db.query(Content).filter(Content.id == content_id).first()
    if not item:
        raise HTTPException(404, "Content not found")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(item, field, value)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{content_id}", response_model=MessageResponse)
def delete_content(
    content_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_admin),
):
    item = db.query(Content).filter(Content.id == content_id).first()
    if not item:
        raise HTTPException(404, "Content not found")
    item.status = ContentStatus.disabled
    db.commit()
    return MessageResponse(message="Content disabled")
