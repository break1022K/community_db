from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import NicknameCheck, NicknameUpdate, UserCreate, UserResponse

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
    except IntegrityError as e:
        db.rollback()
        if "uq_users_nickname" in str(e.orig):
            raise HTTPException(status.HTTP_409_CONFLICT, "이미 사용 중인 닉네임입니다.")
        raise HTTPException(status.HTTP_409_CONFLICT, message)


@router.get("", response_model=list[UserResponse], summary="사용자 목록")
def list_users(db: Session = Depends(get_db)):
    return db.scalars(select(User).order_by(User.id)).all()


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="사용자 생성 (닉네임 선택)")
def create_user(body: UserCreate, db: Session = Depends(get_db)):
    user = User(**body.model_dump())
    db.add(user)
    commit_or_409(db, "이미 사용 중인 username 또는 이메일입니다.")
    db.refresh(user)
    return user


# ※ "/nickname-check" 를 "/{user_id}" 보다 먼저 선언해야 경로가 겹치지 않는다.
@router.get("/nickname-check", response_model=NicknameCheck, summary="[M5] 닉네임 중복 확인")
def check_nickname(nickname: str = Query(..., min_length=2, max_length=30), db: Session = Depends(get_db)):
    taken = db.scalar(select(User.id).where(User.nickname == nickname)) is not None
    return NicknameCheck(nickname=nickname, available=not taken)


@router.get("/{user_id}", response_model=UserResponse, summary="사용자 단건 조회")
def read_user(user_id: int, db: Session = Depends(get_db)):
    return get_user_or_404(db, user_id)


@router.patch(
    "/{user_id}/nickname",
    response_model=UserResponse,
    summary="[M5] 닉네임 설정/변경",
    description="다른 사용자가 이미 쓰는 닉네임이면 409 Conflict.",
)
def update_nickname(user_id: int, body: NicknameUpdate, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    user.nickname = body.nickname
    commit_or_409(db, "닉네임을 저장할 수 없습니다.")
    db.refresh(user)
    return user


@router.delete("/{user_id}/nickname", response_model=UserResponse, summary="[M5] 닉네임 삭제 (NULL 로)")
def clear_nickname(user_id: int, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    user.nickname = None
    db.commit()
    db.refresh(user)
    return user
