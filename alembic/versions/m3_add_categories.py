"""M3: categories 테이블 + posts.category_id FK

Revision ID: m3_categories
Revises: 0001_base
Create Date: 2026-12-04

설계 메모
  - posts.category_id 는 NULL 허용 → 기존 글(seed 30건)은 '미분류'로 남고 seed.py 수정 불필요
  - 카테고리 삭제 시 글은 지우지 않고 category_id 만 NULL (ON DELETE SET NULL)
  - categories.name UNIQUE → 같은 이름 카테고리 중복 생성 불가
  - 기본 카테고리 4개를 고정 id 로 넣어 팀원 전원 동일한 데이터 유지
    (seed.py 의 TRUNCATE 대상이 아니므로 seed 를 다시 돌려도 유지됨)

※ [통합] 원래 부모는 이 브랜치 전용 0001_initial 이었으나 팀 공통 0001_base 로 변경
   (created_at 도 팀 공통에 맞춰 timezone 없는 DateTime 으로 통일)
※ 팀 저장소에서 다른 마이그레이션(M1/M2/M4/M5)과 같은 부모를 가리켜
   multiple heads 가 나면 `alembic merge heads -m "merge"` 로 해결한다.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "m3_categories"
down_revision: Union[str, Sequence[str], None] = "0001_base"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

DEFAULT_CATEGORIES = ["자유", "질문", "정보", "후기"]


def upgrade() -> None:
    # 1) categories 테이블
    categories = op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("name", name="uq_categories_name"),
    )

    # 2) 기본 카테고리 (id 1~4 고정)
    op.bulk_insert(
        categories,
        [{"id": i, "name": n} for i, n in enumerate(DEFAULT_CATEGORIES, start=1)],
    )
    # id 를 직접 넣었으므로 시퀀스를 max(id) 로 맞춰야 다음 INSERT 가 충돌하지 않음
    op.execute(
        "SELECT setval(pg_get_serial_sequence('categories', 'id'), "
        "(SELECT max(id) FROM categories))"
    )

    # 3) posts.category_id (NULL 허용)
    op.add_column("posts", sa.Column("category_id", sa.Integer(), nullable=True))
    op.create_index("ix_posts_category_id", "posts", ["category_id"])
    op.create_foreign_key(
        "fk_posts_category_id_categories",
        "posts", "categories",
        ["category_id"], ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    # upgrade 의 정확한 역순
    op.drop_constraint("fk_posts_category_id_categories", "posts", type_="foreignkey")
    op.drop_index("ix_posts_category_id", table_name="posts")
    op.drop_column("posts", "category_id")
    op.drop_table("categories")
