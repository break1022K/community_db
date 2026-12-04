from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Comment, Post, User
from app.schemas import CommentCreate, CommentResponse

router = APIRouter(prefix="/comments", tags=["comments"])


def get_comment_or_404(db: Session, comment_id: int) -> Comment:
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"댓글을 찾을 수 없습니다. (id={comment_id})")
    return comment


@router.get("", response_model=list[CommentResponse], summary="댓글 목록")
def list_comments(
    post_id: int | None = Query(None, description="특정 게시글의 댓글만"),
    db: Session = Depends(get_db),
):
    stmt = select(Comment).order_by(Comment.id)
    if post_id is not None:
        stmt = stmt.where(Comment.post_id == post_id)
    return db.scalars(stmt).all()


@router.post("", response_model=CommentResponse, status_code=status.HTTP_201_CREATED, summary="댓글 작성")
def create_comment(body: CommentCreate, db: Session = Depends(get_db)):
    if db.get(Post, body.post_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"게시글을 찾을 수 없습니다. (id={body.post_id})")
    if db.get(User, body.user_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"사용자를 찾을 수 없습니다. (id={body.user_id})")
    comment = Comment(**body.model_dump())
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


@router.get("/{comment_id}", response_model=CommentResponse, summary="댓글 단건 조회")
def read_comment(comment_id: int, db: Session = Depends(get_db)):
    return get_comment_or_404(db, comment_id)
