from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Post, User
from app.schemas import PostCreate, PostResponse

router = APIRouter(prefix="/posts", tags=["posts"])


def get_post_or_404(db: Session, post_id: int) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"게시글을 찾을 수 없습니다. (id={post_id})")
    return post


@router.get("", response_model=list[PostResponse], summary="게시글 목록")
def list_posts(
    user_id: int | None = Query(None, description="특정 사용자의 글만"),
    db: Session = Depends(get_db),
):
    stmt = select(Post).order_by(Post.id)
    if user_id is not None:
        stmt = stmt.where(Post.user_id == user_id)
    return db.scalars(stmt).all()


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED, summary="게시글 작성")
def create_post(body: PostCreate, db: Session = Depends(get_db)):
    if db.get(User, body.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"사용자를 찾을 수 없습니다. (id={body.user_id})")
    post = Post(**body.model_dump())
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


@router.get("/{post_id}", response_model=PostResponse, summary="게시글 단건 조회")
def read_post(post_id: int, db: Session = Depends(get_db)):
    return get_post_or_404(db, post_id)
