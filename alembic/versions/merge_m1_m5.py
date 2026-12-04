"""merge M1~M5

Revision ID: merge_m1_m5
Revises: m1_likes, m2_view_count, m3_categories, m4_soft_delete, m5_nickname
Create Date: 2026-12-04 16:14:12.691817
"""
from alembic import op
import sqlalchemy as sa


revision = 'merge_m1_m5'
down_revision = ('m1_likes', 'm2_view_count', 'm3_categories', 'm4_soft_delete', 'm5_nickname')
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
