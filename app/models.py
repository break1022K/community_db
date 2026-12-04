from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    posts: Mapped[list["Post"]] = relationship(back_populates="author")


class Post(Base):
    __tablename__ = "posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    author: Mapped["User"] = relationship(back_populates="posts")


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Like(Base):
    """[M1] 게시글 좋아요. 같은 사람은 같은 글에 한 번만 누를 수 있다."""

    __tablename__ = "likes"
    __table_args__ = (
        # (user_id, post_id) 조합 중복 금지 → 1인 1글 1회. 이름은 마이그레이션과 맞춤.
        # 복합 UNIQUE 인덱스가 user_id 단독 조회도 커버하므로 user_id 인덱스는 따로 두지 않는다.
        UniqueConstraint("user_id", "post_id", name="uq_likes_user_id_post_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    # 게시글별 좋아요 수 집계용 인덱스
    post_id: Mapped[int] = mapped_column(ForeignKey("posts.id", ondelete="CASCADE"), index=True)
    # 좋아요는 수정 개념이 없으므로 created_at 만 둔다.
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # 관계는 Like 쪽에만 둔다(단방향) → 다른 팀원이 고치는 User/Post 클래스를 건드리지 않음.
    # 글/유저 삭제 시 좋아요 삭제는 DB 의 ON DELETE CASCADE 가 처리한다.
    user: Mapped["User"] = relationship()
