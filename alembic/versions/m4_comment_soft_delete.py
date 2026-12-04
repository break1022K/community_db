"""M4: comments.is_deleted 추가 (댓글 숨김, soft delete)

Revision ID: m4_soft_delete
Revises: 0001_base
Create Date: 2026-12-04

- is_deleted BOOLEAN NOT NULL DEFAULT false
    · 댓글을 DELETE 로 지우지 않고 true 로 표시만 한다 → 언제든 false 로 되돌려 복구 가능
    · server_default=false 이므로 기존 댓글(시드 60건)은 upgrade 시 전부 false 로 채워진다
    · seed.py 는 is_deleted 를 넣지 않아도 기본값으로 동작한다
- 부분 인덱스 ix_comments_post_id_visible (post_id) WHERE is_deleted = false
    · 가장 많은 조회 "이 글의 보이는 댓글" 만 인덱스에 담는다
- seed.py FINGERPRINT 는 is_deleted 를 보지 않으므로 upgrade 전/후 지문 동일

※ 팀 저장소에서 다른 M1~M5 와 같은 부모(0001_base)를 가리키면 multiple heads 가 난다.
  해결: alembic merge -m "merge heads" <head1> <head2> ...  또는 down_revision 을 앞 사람 리비전으로 변경
"""
from alembic import op
import sqlalchemy as sa

revision = "m4_soft_delete"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "comments",
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index(
        "ix_comments_post_id_visible",
        "comments",
        ["post_id"],
        postgresql_where=sa.text("is_deleted = false"),
    )


def downgrade():
    op.drop_index("ix_comments_post_id_visible", table_name="comments")
    op.drop_column("comments", "is_deleted")
