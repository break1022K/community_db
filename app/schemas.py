from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ---- users / comments (기본 조회용) ----
class UserOut(ORM):
    id: int
    username: str
    email: str
    created_at: datetime


class CommentOut(ORM):
    id: int
    post_id: int
    user_id: int
    content: str
    created_at: datetime


# ---- M3: categories ----
class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=50, examples=["질문"])


class CategoryOut(ORM):
    id: int
    name: str
    created_at: datetime


class CategoryWithCount(CategoryOut):
    post_count: int


# ---- posts ----
class PostCreate(BaseModel):
    user_id: int = Field(examples=[1])
    title: str = Field(min_length=1, max_length=200)
    content: str
    category_id: int | None = Field(default=None, description="M3: 카테고리 id (없으면 미분류)")


class PostCategoryUpdate(BaseModel):
    category_id: int | None = Field(description="null 이면 카테고리 해제")


class PostOut(ORM):
    id: int
    user_id: int
    title: str
    content: str
    created_at: datetime
    category_id: int | None
    category: CategoryOut | None = None
