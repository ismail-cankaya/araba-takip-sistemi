"""kararlardan öğrenme: ilgilenmeme nedeni ve satıldı işareti

Revision ID: 0008
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ilanlar", sa.Column("ilgilenmeme_nedeni", sa.String(20), nullable=True))
    op.add_column("ilanlar", sa.Column("satildi", sa.Boolean, nullable=False, server_default=sa.false()))


def downgrade() -> None:
    op.drop_column("ilanlar", "satildi")
    op.drop_column("ilanlar", "ilgilenmeme_nedeni")
