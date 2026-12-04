from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PostRead(BaseModel):
    """게시글 응답. view_count 는 응답에만 있고, 작성/수정 요청으로는 바꿀 수 없다."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    content: str
    created_at: datetime
    view_count: int = Field(0, ge=0, description="조회수")


class PostViews(BaseModel):
    post_id: int
    view_count: int = Field(ge=0, description="조회수")
