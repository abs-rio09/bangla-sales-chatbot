"""conversation memory: last topic, last product list, offers shown

Revision ID: b7c1d2e3f4a5
Revises: 43e1dbd56f53
Create Date: 2026-12-10 20:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'b7c1d2e3f4a5'
down_revision: Union[str, Sequence[str], None] = '43e1dbd56f53'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('conversations', sa.Column('last_topic', sa.String(length=20), nullable=True))
    op.add_column('conversations', sa.Column('last_list_ids', sa.String(length=200), nullable=True))
    op.add_column('conversations', sa.Column('shown_offer_ids', sa.String(length=200), nullable=True))


def downgrade() -> None:
    op.drop_column('conversations', 'shown_offer_ids')
    op.drop_column('conversations', 'last_list_ids')
    op.drop_column('conversations', 'last_topic')
