from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(tags=["comments"])


@router.get("/posts/{post_id}/comments", response_model=list[schemas.CommentOut])
def list_comments(post_id: int, db: Session = Depends(get_db)):
    stmt = select(models.Comment).where(models.Comment.post_id == post_id).order_by(models.Comment.id)
    return db.scalars(stmt).all()
