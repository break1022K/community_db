"""댓글 API — [M4] 삭제는 soft delete (is_deleted = true)

- 일반 조회에서는 숨긴 댓글이 보이지 않는다 (include_deleted=true 로만 확인 가능)
- DELETE 는 행을 지우지 않고 숨김 처리 → PATCH /restore 로 복구 가능
"""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Comment, Post, User
from app.schemas import CommentCreate, CommentResponse

router = APIRouter(prefix="/comments", tags=["comments"])


def get_comment_or_404(db: Session, comment_id: int, include_deleted: bool = False) -> Comment:
    comment = db.get(Comment, comment_id)
    if comment is None or (comment.is_deleted and not include_deleted):
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"댓글을 찾을 수 없습니다. (id={comment_id})")
    return comment


@router.get("", response_model=list[CommentResponse], summary="댓글 목록 (숨긴 댓글 제외)")
def list_comments(
    post_id: int | None = Query(None, description="특정 게시글의 댓글만"),
    include_deleted: bool = Query(False, description="[M4] true 면 숨긴 댓글도 포함 (관리/확인용)"),
    db: Session = Depends(get_db),
):
    stmt = select(Comment).order_by(Comment.id)
    if post_id is not None:
        stmt = stmt.where(Comment.post_id == post_id)
    if not include_deleted:
        stmt = stmt.where(Comment.is_deleted.is_(False))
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


@router.get("/{comment_id}", response_model=CommentResponse, summary="댓글 단건 조회 (숨긴 댓글은 404)")
def read_comment(comment_id: int, db: Session = Depends(get_db)):
    return get_comment_or_404(db, comment_id)


@router.delete(
    "/{comment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="[M4] 댓글 숨김 (soft delete)",
    description="행을 지우지 않고 is_deleted = true 로 바꾼다. 이미 숨긴 댓글이면 404.",
)
def soft_delete_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = get_comment_or_404(db, comment_id)
    comment.is_deleted = True
    db.commit()


@router.patch(
    "/{comment_id}/restore",
    response_model=CommentResponse,
    summary="[M4] 숨긴 댓글 복구",
    description="is_deleted = false 로 되돌린다. 숨기지 않은 댓글이면 409.",
)
def restore_comment(comment_id: int, db: Session = Depends(get_db)):
    comment = get_comment_or_404(db, comment_id, include_deleted=True)
    if not comment.is_deleted:
        raise HTTPException(status.HTTP_409_CONFLICT, "숨겨진 댓글이 아닙니다.")
    comment.is_deleted = False
    db.commit()
    db.refresh(comment)
    return comment
