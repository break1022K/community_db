"""M5: users.nickname 추가 (중복 불가)

Revision ID: m5_nickname
Revises: 0001_base
Create Date: 2026-12-04

- nickname VARCHAR(30) NULL
    · NULL 허용 이유: 기존 사용자와 seed.py 는 nickname 을 넣지 않음.
      NOT NULL 로 하면 seed.py 의 INSERT 가 실패한다.
- UNIQUE 제약 uq_users_nickname
    · PostgreSQL 에서 NULL 은 서로 중복으로 보지 않으므로, 닉네임 없는 사용자는 여러 명 가능
    · 값이 있는 닉네임은 DB 차원에서 중복 불가 (API 는 위반 시 409 반환)
- seed.py FINGERPRINT 는 nickname 을 보지 않으므로 upgrade 전/후 지문 동일

※ 팀 저장소에서 다른 M1~M4 와 같은 부모(0001_base)를 가리키면 multiple heads 가 난다.
  해결: alembic merge -m "merge heads" <head1> <head2> ...  또는 down_revision 을 앞 사람 리비전으로 변경
"""
from alembic import op
import sqlalchemy as sa

revision = "m5_nickname"
down_revision = "0001_base"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("nickname", sa.String(30), nullable=True))
    op.create_unique_constraint("uq_users_nickname", "users", ["nickname"])


def downgrade():
    op.drop_constraint("uq_users_nickname", "users", type_="unique")
    op.drop_column("users", "nickname")
