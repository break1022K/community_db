from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["users"])


def get_user_or_404(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, f"사용자를 찾을 수 없습니다. (id={user_id})")
    return user


def commit_or_409(db: Session, message: str):
    """UNIQUE 제약 위반(IntegrityError)을 409 로 바꿔준다. 중복 검사의 최종 책임은 DB 제약."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, message)


@router.get("", response_model=list[UserResponse], summary="사용자 목록")
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="사용자 생성")
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    user = User(**body.model_dump())
    db.add(user)
    commit_or_409(db, "이미 사용 중인 username 또는 이메일입니다.")
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserResponse, summary="사용자 단건 조회")
def read_user(user_id: int, db: Session = Depends(get_db)):
    return get_user_or_404(db, user_id)
