"""M2: posts.view_count 추가 (조회수, 기본값 0, 음수 불가)

Revision ID: m2_view_count
Revises: 0001_base
Create Date: 2026-12-04

- view_count INTEGER NOT NULL DEFAULT 0
    · server_default=0 이므로 기존 글(시드 30건)은 upgrade 시 전부 0 으로 채워진다
    · seed.py 는 view_count 를 넣지 않아도 기본값으로 동작한다 (FINGERPRINT 도 그대로)
- CHECK 제약 ck_posts_view_count_non_negative (view_count >= 0)
    · API 를 거치지 않고 SQL 로 음수를 넣어도 DB 가 막는다

※ [통합] view 브랜치에는 모델(models/post.py)만 있고 마이그레이션 파일이 없어서
   팀 통합 때 이 리비전을 새로 작성했다. 제약 이름은 view 브랜치 모델과 동일.
"""
from alembic import op
import sqlalchemy as sa

revision = "m2_view_count"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "posts",
        sa.Column("view_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.create_check_constraint("ck_posts_view_count_non_negative", "posts", "view_count >= 0")


def downgrade():
    op.drop_constraint("ck_posts_view_count_non_negative", "posts", type_="check")
    op.drop_column("posts", "view_count")
