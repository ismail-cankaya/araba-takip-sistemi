"""ilan_fotograflari: ilan fotoğraflarının adresleri ve görsel model sonuçları (fotoğraflar saklanmaz)

Revision ID: 0016
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ilan_fotograflari",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ilan_id", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("sira", sa.Integer, nullable=False),
        sa.Column("aktif", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("durum", sa.String(10), nullable=False),
        sa.Column("sinif", sa.String(20)),
        sa.Column("okuma", JSONB),
        sa.Column("hata", sa.Text),
        sa.Column("model", sa.String(60)),
        sa.Column("surum", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ilk_gorulme", sa.DateTime(timezone=True), nullable=False),
        sa.Column("zaman", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("ilan_id", "url"),
    )


def downgrade() -> None:
    op.drop_table("ilan_fotograflari")
