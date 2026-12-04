"""M3: 카테고리 API"""
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/categories", tags=["M3 categories"])


@router.get("", response_model=list[schemas.CategoryWithCount])
def list_categories(db: Session = Depends(get_db)):
    """카테고리 목록 + 카테고리별 게시글 수"""
    stmt = (
        select(models.Category, func.count(models.Post.id))
        .outerjoin(models.Post, models.Post.category_id == models.Category.id)
        .group_by(models.Category.id)
        .order_by(models.Category.id)
    )
    return [
        schemas.CategoryWithCount(id=c.id, name=c.name, created_at=c.created_at, post_count=n)
        for c, n in db.execute(stmt).all()
    ]


@router.post("", response_model=schemas.CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(body: schemas.CategoryCreate, db: Session = Depends(get_db)):
    category = models.Category(name=body.name.strip())
    db.add(category)
    try:
        db.commit()
    except IntegrityError:  # UNIQUE(name) 위반
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "이미 존재하는 카테고리 이름입니다.")
    db.refresh(category)
    return category


@router.get("/{category_id}/posts", response_model=list[schemas.PostOut])
def list_posts_in_category(category_id: int, db: Session = Depends(get_db)):
    if db.get(models.Category, category_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "카테고리를 찾을 수 없습니다.")
    stmt = select(models.Post).where(models.Post.category_id == category_id).order_by(models.Post.id)
    return db.scalars(stmt).all()


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    """삭제 시 소속 글은 남고 category_id 만 NULL (ON DELETE SET NULL)"""
    category = db.get(models.Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "카테고리를 찾을 수 없습니다.")
    db.delete(category)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
