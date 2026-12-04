"""
ORM 모델 — 기본 스키마 (alembic/versions/0001_base_schema.py 와 일치)

기능 추가(M1~M5) 시:
  1) 여기 모델에 컬럼/테이블 추가
  2) alembic/versions/ 에 마이그레이션 파일 작성 (down_revision = "0001_base")
  3) 마이그레이션의 제약/인덱스 이름을 모델과 똑같이 맞춘다
"""
from datetime import datetime

from sqlalchemy import (
    Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func, text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"
    # [M5] 제약 이름을 마이그레이션과 맞춤 → API 에서 이 이름으로 닉네임 중복을 구분
    __table_args__ = (UniqueConstraint("nickname", name="uq_users_nickname"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    # [M5] 닉네임 — 중복 불가(UNIQUE). 기존 사용자/시드 데이터는 값이 없으므로 NULL 허용.
    nickname: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    posts: Mapped[list["Post"]] = relationship(back_populates="author")


class Category(Base):
    """[M3] 카테고리. 삭제해도 글은 남고 posts.category_id 만 NULL (ON DELETE SET NULL)."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    posts: Mapped[list["Post"]] = relationship(back_populates="category", passive_deletes=True)


class Post(Base):
    __tablename__ = "posts"
    # [M2] 음수 조회수 차단 (마이그레이션의 CHECK 제약과 이름을 맞춤)
    __table_args__ = (
        CheckConstraint("view_count >= 0", name="ck_posts_view_count_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    # [M2] 조회수 — 기본값 0, NOT NULL, 음수 불가
    view_count: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    # [M3] 카테고리 FK (NULL 허용 → 기존 글/seed 데이터는 '미분류')
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id", ondelete="SET NULL"), index=True)

    author: Mapped["User"] = relationship(back_populates="posts")
    category: Mapped["Category | None"] = relationship(back_populates="posts")


class Comment(Base):
    __tablename__ = "comments"
    # [M4] 마이그레이션의 부분 인덱스와 이름/조건을 맞춤 → autogenerate 시 불필요한 diff 방지
    __table_args__ = (
        Index("ix_comments_post_id_visible", "post_id", postgresql_where=text("is_deleted = false")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    # [M4] 댓글 숨김(soft delete) — 실제로 지우지 않고 true 로 표시만 한다.
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("false"))


class Like(Base):
    """[M1] 게시글 좋아요. 같은 사람은 같은 글에 한 번만 누를 수 있다."""

    __tablename__ = "likes"
    __table_args__ = (
        # (user_id, post_id) 조합 중복 금지 → 1인 1글 1회. 이름은 마이그레이션과 맞춤.
        UniqueConstraint("user_id", "post_id", name="uq_likes_user_id_post_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped["User"] = relationship()
