"""aynı aracı birleştirme: araclar, ilanlar.arac_id, arac_ayrimlari

Revision ID: 0007
"""

import sqlalchemy as sa
from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "araclar",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("olusturma", sa.DateTime(timezone=True), nullable=False),
    )
    op.add_column("ilanlar", sa.Column("arac_id", sa.Integer,
                                       sa.ForeignKey("araclar.id", ondelete="SET NULL"), nullable=True))
    op.create_index("ix_ilanlar_arac_id", "ilanlar", ["arac_id"])
    op.create_table(
        "arac_ayrimlari",
        sa.Column("ilan_a", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ilan_b", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("arac_ayrimlari")
    op.drop_index("ix_ilanlar_arac_id", "ilanlar")
    op.drop_column("ilanlar", "arac_id")
    op.drop_table("araclar")
