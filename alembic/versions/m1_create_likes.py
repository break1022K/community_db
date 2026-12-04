"""M1: likes 테이블 추가 (같은 사람이 같은 글에 한 번만)

Revision ID: m1_likes
Revises: 0001_base
Create Date: 2026-12-04

- likes (id, user_id, post_id, created_at)
- UNIQUE (user_id, post_id) 제약 uq_likes_user_id_post_id
    · 한 사람이 한 글에 좋아요 1회. API 를 거치지 않고 SQL 로 넣어도 DB 가 막는다.
    · API 는 위반 시 409 반환
- FK 는 모두 ON DELETE CASCADE → 글/유저가 지워지면 좋아요도 함께 삭제
- post_id 인덱스: 글별 좋아요 수 집계용
    (user_id 단독 조회는 UNIQUE(user_id, post_id) 복합 인덱스가 커버)
- seed.py 는 TRUNCATE ... CASCADE 를 쓰므로 likes 도 함께 비워지고, FINGERPRINT 는 그대로

※ M2~M5 도 0001_base 를 부모로 두므로 팀 저장소에서 합치면 multiple heads 가 난다.
  해결: alembic merge -m "merge M1~M5" heads
"""
from alembic import op
import sqlalchemy as sa

revision = "m1_likes"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "likes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("user_id", sa.Integer, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("post_id", sa.Integer, sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime, nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", "post_id", name="uq_likes_user_id_post_id"),
    )


def downgrade():
    op.drop_table("likes")   # 인덱스·제약은 테이블과 함께 삭제된다
