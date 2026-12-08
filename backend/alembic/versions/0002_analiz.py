"""analiz tabloları: ilan_detaylari, degerlemeler, ai_yanitlari

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-09
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

TZ = sa.DateTime(timezone=True)


def _ilan_fk():
    return sa.ForeignKey("ilanlar.id", ondelete="CASCADE")


def upgrade() -> None:
    op.create_table(
        "ilan_detaylari",
        sa.Column("ilan_id", sa.Integer, _ilan_fk(), primary_key=True),
        sa.Column("metin_ozeti", sa.String(64), nullable=False),
        sa.Column("alanlar", postgresql.JSONB, nullable=False),
        sa.Column("kaynak", sa.String(60), nullable=False),
        sa.Column("durum", sa.String(10), nullable=False),
        sa.Column("hata", sa.Text),
        sa.Column("zaman", TZ, nullable=False),
    )
    op.create_table(
        "degerlemeler",
        sa.Column("ilan_id", sa.Integer, _ilan_fk(), primary_key=True),
        sa.Column("adil_deger", sa.BigInteger, nullable=False),
        sa.Column("alt", sa.BigInteger, nullable=False),
        sa.Column("ust", sa.BigInteger, nullable=False),
        sa.Column("sapma_yuzde", sa.Float, nullable=False),
        sa.Column("orneklem", sa.Integer, nullable=False),
        sa.Column("zaman", TZ, nullable=False),
    )
    op.create_table(
        "ai_yanitlari",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ilan_id", sa.Integer, _ilan_fk(), nullable=False, index=True),
        sa.Column("tur", sa.String(30), nullable=False),
        sa.Column("girdi_ozeti", sa.String(64), nullable=False),
        sa.Column("icerik", postgresql.JSONB, nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("zaman", TZ, nullable=False),
    )


def downgrade() -> None:
    for t in ["ai_yanitlari", "degerlemeler", "ilan_detaylari"]:
        op.drop_table(t)
