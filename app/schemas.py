"""요청/응답 스키마 — 기능 추가 시 해당 테이블 섹션에 필드를 추가한다."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ---- users ----------------------------------------------------------------
# [M5] 닉네임 규칙: 2~30자, 앞뒤 공백 불가
NICKNAME_PATTERN = r"^\S(.*\S)?$"


class UserCreate(BaseModel):
    username: str = Field(..., max_length=50, examples=["kate"])
    email: str = Field(..., max_length=100, examples=["kate@community.test"])
    nickname: str | None = Field(None, min_length=2, max_length=30, pattern=NICKNAME_PATTERN, examples=["케이트"])  # [M5]


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    nickname: str | None  # [M5]
    created_at: datetime


class NicknameUpdate(BaseModel):  # [M5]
    nickname: str = Field(..., min_length=2, max_length=30, pattern=NICKNAME_PATTERN, examples=["앨리스"])


class NicknameCheck(BaseModel):  # [M5]
    nickname: str
    available: bool


# ---- categories [M3] ------------------------------------------------------
class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, examples=["공지"])


class CategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    created_at: datetime


class CategoryWithCount(CategoryResponse):
    post_count: int


# ---- posts ----------------------------------------------------------------
class PostCreate(BaseModel):
    user_id: int = Field(..., examples=[1])
    title: str = Field(..., min_length=1, max_length=200, examples=["첫 글입니다"])
    content: str = Field(..., min_length=1, examples=["내용"])
    category_id: int | None = Field(None, description="[M3] 카테고리 id (없으면 미분류)")


class PostCategoryUpdate(BaseModel):  # [M3]
    category_id: int | None = Field(..., description="null 이면 카테고리 해제")


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    content: str
    category_id: int | None  # [M3]
    view_count: int = Field(0, ge=0, description="[M2] 조회수 (응답 전용, 요청으로 바꿀 수 없음)")
    created_at: datetime


class PostViews(BaseModel):  # [M2]
    post_id: int
    view_count: int = Field(..., ge=0)


# ---- comments -------------------------------------------------------------
class CommentCreate(BaseModel):
    post_id: int = Field(..., examples=[1])
    user_id: int = Field(..., examples=[2])
    content: str = Field(..., min_length=1, max_length=1000, examples=["좋은 글 감사합니다!"])


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    post_id: int
    user_id: int
    content: str
    is_deleted: bool  # [M4]
    created_at: datetime
