"""[M1] 게시글 좋아요 API — 같은 사람이 같은 글에 한 번만."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Like, Post, User

router = APIRouter(tags=["likes"])


# ---------------------------------------------------------------------------
# 스키마 — 공용 app/schemas.py 와 취합 시 충돌하지 않도록 이 파일 안에 둔다.
# ---------------------------------------------------------------------------
class LikeCreate(BaseModel):
    # 인증 기능이 없으므로 좋아요를 누르는 사용자 id 를 직접 받는다.
    user_id: int = Field(..., examples=[1])


class LikeUser(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str


class LikeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    user: LikeUser
    created_at: datetime


class PostLikes(BaseModel):
    post_id: int
    count: int
    users: list[LikeUser]


def ensure_post(db: Session, post_id: int) -> None:
    if db.get(Post, post_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"게시글을 찾을 수 없습니다. (id={post_id})")


@router.post(
    "/posts/{post_id}/likes",
    response_model=LikeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="[M1] 좋아요 누르기",
    description="같은 사용자가 같은 글에 다시 누르면 409 Conflict.",
    responses={409: {"description": "이미 좋아요를 누른 게시글"}},
)
def create_like(post_id: int, body: LikeCreate, db: Session = Depends(get_db)):
    ensure_post(db, post_id)
    if db.get(User, body.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"사용자를 찾을 수 없습니다. (id={body.user_id})")

    like = Like(post_id=post_id, user_id=body.user_id)
    db.add(like)
    try:
        db.commit()
    except IntegrityError as e:
        # 중복 검사의 최종 책임은 DB 의 UNIQUE(user_id, post_id) 제약
        db.rollback()
        if "uq_likes_user_id_post_id" in str(e.orig):
            raise HTTPException(status.HTTP_409_CONFLICT, "이미 좋아요를 누른 게시글입니다.")
        raise
    db.refresh(like)
    return like


@router.get("/posts/{post_id}/likes", response_model=PostLikes, summary="[M1] 게시글 좋아요 수 / 누른 사람 목록")
def list_likes(post_id: int, db: Session = Depends(get_db)):
    ensure_post(db, post_id)
    likes = db.scalars(
        select(Like).options(selectinload(Like.user)).where(Like.post_id == post_id).order_by(Like.id)
    ).all()
    return PostLikes(post_id=post_id, count=len(likes), users=[like.user for like in likes])


@router.delete(
    "/posts/{post_id}/likes/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="[M1] 좋아요 취소",
)
def delete_like(post_id: int, user_id: int, db: Session = Depends(get_db)):
    like = db.scalar(select(Like).where(Like.post_id == post_id, Like.user_id == user_id))
    if like is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "좋아요 기록이 없습니다.")
    db.delete(like)
    db.commit()
