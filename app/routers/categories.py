"""[M3] 카테고리 API"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Category, Post
from app.schemas import CategoryCreate, CategoryResponse, CategoryWithCount, PostResponse

router = APIRouter(prefix="/categories", tags=["categories"])


def get_category_or_404(db: Session, category_id: int) -> Category:
    category = db.get(Category, category_id)
    if category is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"카테고리를 찾을 수 없습니다. (id={category_id})")
    return category


@router.get("", response_model=list[CategoryWithCount], summary="[M3] 카테고리 목록 + 글 수")
def list_categories(db: Session = Depends(get_db)):
    stmt = (
        select(Category, func.count(Post.id))
        .outerjoin(Post, Post.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.id)
    )
    return [
        CategoryWithCount(id=c.id, name=c.name, created_at=c.created_at, post_count=n)
        for c, n in db.execute(stmt).all()
    ]


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED,
             summary="[M3] 카테고리 생성 (이름 중복이면 409)")
def create_category(body: CategoryCreate, db: Session = Depends(get_db)):
    category = Category(name=body.name.strip())
    db.add(category)
    try:
        db.commit()
    except IntegrityError:  # UNIQUE(name) 위반
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "이미 존재하는 카테고리 이름입니다.")
    db.refresh(category)
    return category


@router.get("/{category_id}/posts", response_model=list[PostResponse], summary="[M3] 카테고리별 글 목록")
def list_posts_in_category(category_id: int, db: Session = Depends(get_db)):
    get_category_or_404(db, category_id)
    return db.scalars(select(Post).where(Post.category_id == category_id).order_by(Post.id)).all()


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="[M3] 카테고리 삭제 (소속 글은 남고 category_id 만 NULL)")
def delete_category(category_id: int, db: Session = Depends(get_db)):
    db.delete(get_category_or_404(db, category_id))
    db.commit()
