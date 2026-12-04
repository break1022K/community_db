from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Post, User
from app.schemas import PostCategoryUpdate, PostCreate, PostResponse, PostViews

router = APIRouter(prefix="/posts", tags=["posts"])


def get_post_or_404(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"게시글을 찾을 수 없습니다. (id={post_id})")
    return post


def check_category(db: Session, category_id: int | None):
    """[M3] category_id 가 주어졌으면 실제 존재하는지 확인"""
    if category_id is not None and db.get(Category, category_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"카테고리를 찾을 수 없습니다. (id={category_id})")


@router.get("", response_model=list[PostResponse], summary="게시글 목록 (조회수 증가 없음)")
def list_posts(
    user_id: int | None = Query(None, description="특정 사용자의 글만"),
    category_id: int | None = Query(None, description="[M3] 이 카테고리의 글만"),
    uncategorized: bool = Query(False, description="[M3] true 면 미분류 글만"),
    db: Session = Depends(get_db),
):
    stmt = select(Post).order_by(Post.id)
    if user_id is not None:
        stmt = stmt.where(Post.user_id == user_id)
    if uncategorized:
        stmt = stmt.where(Post.category_id.is_(None))
    elif category_id is not None:
        stmt = stmt.where(Post.category_id == category_id)
    return db.scalars(stmt).all()


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED, summary="게시글 작성")
def create_post(body: PostCreate, db: Session = Depends(get_db)):
    if db.get(User, body.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"사용자를 찾을 수 없습니다. (id={body.user_id})")
    check_category(db, body.category_id)
    post = Post(**body.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.get("/{post_id}", response_model=PostResponse, summary="게시글 상세 ([M2] 조회수 +1)")
def read_post(post_id: int, db: Session = Depends(get_db)):
    post = get_post_or_404(db, post_id)
    # [M2] UPDATE posts SET view_count = view_count + 1 → 동시 요청에도 숫자가 꼬이지 않음
    post.view_count = Post.view_count + 1
    db.commit()
    db.refresh(post)
    return post


@router.get("/{post_id}/views", response_model=PostViews, summary="[M2] 조회수만 조회 (증가 없음)")
def read_post_views(post_id: int, db: Session = Depends(get_db)):
    count = db.scalar(select(Post.view_count).where(Post.id == post_id))
    if count is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"게시글을 찾을 수 없습니다. (id={post_id})")
    return PostViews(post_id=post_id, view_count=count)


@router.patch("/{post_id}/category", response_model=PostResponse, summary="[M3] 게시글 카테고리 지정/해제")
def set_post_category(post_id: int, body: PostCategoryUpdate, db: Session = Depends(get_db)):
    post = get_post_or_404(db, post_id)
    check_category(db, body.category_id)
    post.category_id = body.category_id
    db.commit()
    db.refresh(post)
    return post
