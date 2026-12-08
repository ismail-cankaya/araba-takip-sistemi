"""tramer/ekspertiz rapor analizleri

Revision ID: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "rapor_analizleri",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ilan_id", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), nullable=False),
        sa.Column("tur", sa.String(20), nullable=False),
        sa.Column("metin_ozeti", sa.String(64), nullable=False),
        sa.Column("alanlar", JSONB, nullable=False),
        sa.Column("kaynak", sa.String(100), nullable=False),
        sa.Column("durum", sa.String(20), nullable=False),
        sa.Column("hata", sa.Text),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_rapor_analizleri_ilan_id", "rapor_analizleri", ["ilan_id"])


def downgrade() -> None:
    op.drop_table("rapor_analizleri")
