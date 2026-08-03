from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from core.database import get_db
from core.deps import get_current_user
from models.models import User, WatchHistory, Favorite, Content
from schemas.schemas import WatchHistoryOut, FavoriteOut, MessageResponse

router = APIRouter(prefix="/profile", tags=["Profile"])


@router.get("/history", response_model=List[WatchHistoryOut])
def get_watch_history(
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(WatchHistory)
        .options(joinedload(WatchHistory.content))
        .filter(WatchHistory.user_id == current_user.id)
        .order_by(WatchHistory.watched_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.delete("/history/{history_id}", response_model=MessageResponse)
def delete_history_item(
    history_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.query(WatchHistory).filter(
        WatchHistory.id == history_id,
        WatchHistory.user_id == current_user.id,
    ).first()
    if not item:
        raise HTTPException(404, "History item not found")
    db.delete(item)
    db.commit()
    return MessageResponse(message="History item removed")


@router.get("/favorites", response_model=List[FavoriteOut])
def get_favorites(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Favorite)
        .options(joinedload(Favorite.content))
        .filter(Favorite.user_id == current_user.id)
        .order_by(Favorite.added_at.desc())
        .all()
    )


@router.post("/favorites/{content_id}", response_model=FavoriteOut)
def add_favorite(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    content = db.query(Content).filter(Content.id == content_id).first()
    if not content:
        raise HTTPException(404, "Content not found")

    existing = db.query(Favorite).filter(
        Favorite.user_id == current_user.id,
        Favorite.content_id == content_id,
    ).first()
    if existing:
        return existing

    fav = Favorite(user_id=current_user.id, content_id=content_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return fav


@router.delete("/favorites/{content_id}", response_model=MessageResponse)
def remove_favorite(
    content_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    fav = db.query(Favorite).filter(
        Favorite.user_id == current_user.id,
        Favorite.content_id == content_id,
    ).first()
    if not fav:
        raise HTTPException(404, "Favorite not found")
    db.delete(fav)
    db.commit()
    return MessageResponse(message="Removed from favorites")
