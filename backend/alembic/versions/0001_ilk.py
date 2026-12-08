"""ilk şema

Revision ID: 0001
Revises:
Create Date: 2026-12-08
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "aramalar",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ad", sa.String(200), nullable=False),
        sa.Column("filtreler", postgresql.JSONB, nullable=False),
        sa.Column("linkler", postgresql.JSONB, nullable=False),
        sa.Column("saatler", postgresql.JSONB, nullable=False),
        sa.Column("bildirim", sa.Boolean, nullable=False),
        sa.Column("aktif", sa.Boolean, nullable=False),
        sa.Column("olusturma", TZ, server_default=sa.func.now(), nullable=False),
        sa.Column("guncelleme", TZ, server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "ilanlar",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("kaynak", sa.String(20), nullable=False),
        sa.Column("kaynak_ilan_no", sa.String(40), nullable=False),
        sa.Column("url", sa.Text, nullable=False),
        sa.Column("model_adi", sa.String(300)),
        sa.Column("marka", sa.String(100)),
        sa.Column("marka_anahtar", sa.String(100), index=True),
        sa.Column("model", sa.String(100)),
        sa.Column("model_anahtar", sa.String(100)),
        sa.Column("seri", sa.String(200)),
        sa.Column("yil", sa.Integer),
        sa.Column("km", sa.Integer),
        sa.Column("yakit", sa.String(20)),
        sa.Column("vites", sa.String(20)),
        sa.Column("kasa", sa.String(50)),
        sa.Column("renk", sa.String(50)),
        sa.Column("il", sa.String(100)),
        sa.Column("ilce", sa.String(100)),
        sa.Column("satici_tipi", sa.String(20)),
        sa.Column("resim_url", sa.Text),
        sa.Column("ilan_tarihi", sa.Date),
        sa.Column("ilk_gorulme", TZ, nullable=False),
        sa.Column("son_gorulme", TZ, nullable=False),
        sa.Column("son_fiyat", sa.BigInteger, nullable=False),
        sa.Column("takip", sa.Boolean, nullable=False),
        sa.Column("ilgilenmiyorum", sa.Boolean, nullable=False),
        sa.Column("notu", sa.Text),
        sa.UniqueConstraint("kaynak", "kaynak_ilan_no", name="uq_ilan_kaynak_no"),
    )
    op.create_table(
        "fiyat_goruntuleri",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ilan_id", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("zaman", TZ, nullable=False),
        sa.Column("fiyat", sa.BigInteger, nullable=False),
    )
    op.create_table(
        "arama_ilan",
        sa.Column("arama_id", sa.Integer, sa.ForeignKey("aramalar.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ilan_id", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("ilk_eslesme", TZ, nullable=False),
        sa.Column("filtre_ici", sa.Boolean, nullable=False),
    )
    op.create_table(
        "yakalamalar",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("arama_id", sa.Integer, sa.ForeignKey("aramalar.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("kaynak", sa.String(20), nullable=False),
        sa.Column("sayfa_url", sa.Text, nullable=False),
        sa.Column("sayfa_no", sa.Integer),
        sa.Column("site_toplam", sa.Integer),
        sa.Column("site_toplam_sayfa", sa.Integer),
        sa.Column("okunan", sa.Integer, nullable=False),
        sa.Column("yeni", sa.Integer, nullable=False),
        sa.Column("fiyat_degisen", sa.Integer, nullable=False),
        sa.Column("filtre_disi", sa.Integer, nullable=False),
        sa.Column("atlanan", sa.Integer, nullable=False),
        sa.Column("durum", sa.String(10), nullable=False),
        sa.Column("hata_turu", sa.String(30)),
        sa.Column("hata_mesaji", sa.Text),
        sa.Column("zaman", TZ, nullable=False),
    )
    op.create_table(
        "marka_model_agaci",
        sa.Column("kaynak", sa.String(20), primary_key=True),
        sa.Column("guncelleme", TZ, nullable=False),
        sa.Column("agac", postgresql.JSONB, nullable=False),
    )


def downgrade() -> None:
    for t in ["marka_model_agaci", "yakalamalar", "arama_ilan", "fiyat_goruntuleri", "ilanlar", "aramalar"]:
        op.drop_table(t)
