from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

# [M5] 닉네임 규칙: 2~30자, 앞뒤 공백 불가
NicknameStr = Field(..., min_length=2, max_length=30, pattern=r"^\S(.*\S)?$", examples=["앨리스"])


class UserCreate(BaseModel):
    username: str = Field(..., max_length=50, examples=["kate"])
    email: str = Field(..., max_length=100, examples=["kate@community.test"])
    nickname: str | None = Field(None, min_length=2, max_length=30, pattern=r"^\S(.*\S)?$", examples=["케이트"])


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    nickname: str | None
    created_at: datetime


class NicknameUpdate(BaseModel):
    nickname: str = NicknameStr


class NicknameCheck(BaseModel):
    nickname: str
    available: bool
