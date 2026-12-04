from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Post
from app.schemas.post import PostRead, PostViews

router = APIRouter(prefix="/posts", tags=["posts"])
NOT_FOUND = {404: {"description": "게시글을 찾을 수 없음"}}


@router.get("", response_model=list[PostRead], summary="게시글 목록 (조회수 증가 없음)")
def list_posts(
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return db.scalars(select(Post).order_by(Post.id).limit(limit)).all()


@router.get("/{post_id}", response_model=PostRead, summary="게시글 상세 (조회수 +1)",
            responses=NOT_FOUND)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(404, "게시글을 찾을 수 없습니다.")
    # UPDATE posts SET view_count = view_count + 1 → 동시 요청에도 숫자가 안 꼬임
    post.view_count = Post.view_count + 1
    db.commit()
    db.refresh(post)
    return post


@router.get("/{post_id}/views", response_model=PostViews, summary="조회수만 조회 (증가 없음)",
            responses=NOT_FOUND)
def get_post_views(post_id: int, db: Session = Depends(get_db)):
    count = db.scalar(select(Post.view_count).where(Post.id == post_id))
    if count is None:
        raise HTTPException(404, "게시글을 찾을 수 없습니다.")
    return PostViews(post_id=post_id, view_count=count)
