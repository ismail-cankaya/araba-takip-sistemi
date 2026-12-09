"""günlük özetler

Revision ID: 0006
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "gunluk_ozetler",
        sa.Column("tarih", sa.Date, primary_key=True),
        sa.Column("veri", JSONB, nullable=False),
        sa.Column("metin", sa.Text, nullable=False),
        sa.Column("yorum", sa.Text),
        sa.Column("yorum_kaynagi", sa.String(100)),
        sa.Column("gonderildi", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("gunluk_ozetler")
