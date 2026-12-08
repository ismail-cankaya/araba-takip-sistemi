"""maliyet ayarları

Revision ID: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "maliyet_ayarlari",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("degerler", JSONB, nullable=False),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("maliyet_ayarlari")
