"""otomatik tarama: iş tablosu, arama programı ve tarama ayarları

Revision ID: 0009
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("aramalar", sa.Column("otomatik", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("aramalar", sa.Column("program", JSONB, nullable=False, server_default=sa.text("'[]'::jsonb")))
    op.add_column("aramalar", sa.Column("tarama_ayarlari", JSONB, nullable=False,
                                        server_default=sa.text("'{}'::jsonb")))
    op.create_table(
        "tarama_isleri",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("arama_id", sa.Integer, sa.ForeignKey("aramalar.id", ondelete="CASCADE"), nullable=True),
        sa.Column("site", sa.String(20), nullable=False),
        sa.Column("mod", sa.String(10), nullable=False),
        sa.Column("tetikleyen", sa.String(10), nullable=False),
        sa.Column("durum", sa.String(25), nullable=False, server_default="bekliyor"),
        sa.Column("sebep", sa.Text, nullable=True),
        sa.Column("ilerleme", sa.String(200), nullable=True),
        sa.Column("devam_istendi", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("iptal_istendi", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("planlanan", sa.DateTime(timezone=True), nullable=False),
        sa.Column("baslangic", sa.DateTime(timezone=True), nullable=True),
        sa.Column("bitis", sa.DateTime(timezone=True), nullable=True),
        *[sa.Column(ad, sa.Integer, nullable=False, server_default="0") for ad in (
            "sayfa_sayisi", "ilan_okunan", "yeni", "fiyat_degisen", "detay_acilan", "analiz_edilen",
            "aciklama_okunamayan")],
    )
    op.create_index("ix_tarama_isleri_arama_id", "tarama_isleri", ["arama_id"])
    op.create_index("ix_tarama_isleri_site_durum", "tarama_isleri", ["site", "durum"])


def downgrade() -> None:
    op.drop_table("tarama_isleri")
    op.drop_column("aramalar", "tarama_ayarlari")
    op.drop_column("aramalar", "program")
    op.drop_column("aramalar", "otomatik")
