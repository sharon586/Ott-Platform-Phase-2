from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session
from datetime import datetime
import os, mimetypes
from core.database import get_db
from core.deps import require_jwt_and_api_key
from models.models import User, Content, ContentType, ContentStatus, PlanType, Subscription, WatchHistory

router = APIRouter(prefix="/stream", tags=["Streaming"])

PLAN_RANK = {PlanType.free: 0, PlanType.basic: 1, PlanType.premium: 2}

CHUNK_SIZE = 1024 * 1024  # 1 MB


def check_plan_access(user: User, content: Content, db: Session):
    sub = db.query(Subscription).filter(Subscription.user_id == user.id).first()
    user_plan = PlanType.free
    if sub and sub.is_active:
        if sub.expires_at is None or sub.expires_at > datetime.utcnow():
            user_plan = sub.plan
        else:
            sub.is_active = False
            db.commit()

    if PLAN_RANK[user_plan] < PLAN_RANK[content.required_plan]:
        raise HTTPException(
            status_code=403,
            detail=f"Upgrade to {content.required_plan.value} plan to access this content",
        )


def ranged_file_response(file_path: str, request: Request) -> StreamingResponse:
    file_size = os.path.getsize(file_path)
    mime_type, _ = mimetypes.guess_type(file_path)
    mime_type = mime_type or "application/octet-stream"

    range_header = request.headers.get("Range")

    def iterfile(start: int, end: int):
        with open(file_path, "rb") as f:
            f.seek(start)
            remaining = end - start + 1
            while remaining > 0:
                chunk = f.read(min(CHUNK_SIZE, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    if range_header:
        range_val = range_header.strip().replace("bytes=", "")
        range_start, range_end = range_val.split("-")
        start = int(range_start)
        end = int(range_end) if range_end else file_size - 1
        end = min(end, file_size - 1)
        content_length = end - start + 1

        return StreamingResponse(
            iterfile(start, end),
            status_code=206,
            headers={
                "Content-Range": f"bytes {start}-{end}/{file_size}",
                "Accept-Ranges": "bytes",
                "Content-Length": str(content_length),
                "Content-Type": mime_type,
            },
            media_type=mime_type,
        )

    return StreamingResponse(
        iterfile(0, file_size - 1),
        status_code=200,
        headers={
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Content-Type": mime_type,
        },
        media_type=mime_type,
    )


@router.get("/video/{content_id}")
def stream_video(
    content_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_jwt_and_api_key),
):
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.status == ContentStatus.active,
    ).first()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    if content.content_type == ContentType.music:
        raise HTTPException(status_code=400, detail="Use /stream/music for audio content")

    check_plan_access(current_user, content, db)

    if not os.path.exists(content.file_path):
        raise HTTPException(status_code=404, detail="Media file not found on server")

    # Update view count and history
    content.view_count += 1
    history = db.query(WatchHistory).filter(
        WatchHistory.user_id == current_user.id,
        WatchHistory.content_id == content_id,
    ).first()
    if history:
        history.watched_at = datetime.utcnow()
    else:
        db.add(WatchHistory(user_id=current_user.id, content_id=content_id))
    db.commit()

    return ranged_file_response(content.file_path, request)


@router.get("/music/{content_id}")
def stream_music(
    content_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_jwt_and_api_key),
):
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.status == ContentStatus.active,
    ).first()

    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    if content.content_type != ContentType.music:
        raise HTTPException(status_code=400, detail="Use /stream/video for video content")

    check_plan_access(current_user, content, db)

    if not os.path.exists(content.file_path):
        raise HTTPException(status_code=404, detail="Media file not found on server")

    content.view_count += 1
    history = db.query(WatchHistory).filter(
        WatchHistory.user_id == current_user.id,
        WatchHistory.content_id == content_id,
    ).first()
    if history:
        history.watched_at = datetime.utcnow()
    else:
        db.add(WatchHistory(user_id=current_user.id, content_id=content_id))
    db.commit()

    return ranged_file_response(content.file_path, request)


@router.put("/progress")
def update_progress(
    content_id: int,
    progress_seconds: int,
    completed: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_jwt_and_api_key),
):
    history = db.query(WatchHistory).filter(
        WatchHistory.user_id == current_user.id,
        WatchHistory.content_id == content_id,
    ).first()
    if history:
        history.progress_seconds = progress_seconds
        history.completed = completed
        history.watched_at = datetime.utcnow()
        db.commit()
    return {"message": "Progress updated"}
