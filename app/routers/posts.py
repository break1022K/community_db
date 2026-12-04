from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/posts", tags=["posts"])


def _check_category(db: Session, category_id: int | None):
    if category_id is not None and db.get(models.Category, category_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "카테고리를 찾을 수 없습니다.")


@router.get("", response_model=list[schemas.PostOut])
def list_posts(
    category_id: int | None = Query(None, description="M3: 이 카테고리의 글만"),
    uncategorized: bool = Query(False, description="M3: true 면 미분류 글만"),
    db: Session = Depends(get_db),
):
    stmt = select(models.Post).order_by(models.Post.id)
    if uncategorized:
        stmt = stmt.where(models.Post.category_id.is_(None))
    elif category_id is not None:
        stmt = stmt.where(models.Post.category_id == category_id)
    return db.scalars(stmt).all()


@router.get("/{post_id}", response_model=schemas.PostOut)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.get(models.Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "게시글을 찾을 수 없습니다.")
    return post


@router.post("", response_model=schemas.PostOut, status_code=status.HTTP_201_CREATED)
def create_post(body: schemas.PostCreate, db: Session = Depends(get_db)):
    if db.get(models.User, body.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "사용자를 찾을 수 없습니다.")
    _check_category(db, body.category_id)
    post = models.Post(**body.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.patch("/{post_id}/category", response_model=schemas.PostOut)
def set_post_category(post_id: int, body: schemas.PostCategoryUpdate, db: Session = Depends(get_db)):
    """M3: 게시글 카테고리 지정/해제"""
    post = db.get(models.Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "게시글을 찾을 수 없습니다.")
    _check_category(db, body.category_id)
    post.category_id = body.category_id
    db.commit()
    db.refresh(post)
    return post
