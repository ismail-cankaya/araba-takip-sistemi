"""hasar özeti: ilanlarda site/birleşik hasar sütunları ve hasar tercihi tablosu

Revision ID: 0010
"""

import json

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

from app import hasar

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ilanlar", sa.Column("site_hasar", JSONB, nullable=True))
    op.add_column("ilanlar", sa.Column("hasar", JSONB, nullable=True))
    op.create_table(
        "hasar_tercihi",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("degerler", JSONB, nullable=False),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )
    baglanti = op.get_bind()
    for ilan_id, alanlar in baglanti.execute(sa.text("SELECT ilan_id, alanlar FROM ilan_detaylari")).all():
        birlesik = hasar.birlestir(None, alanlar or {})
        baglanti.execute(sa.text("UPDATE ilanlar SET hasar = CAST(:h AS jsonb) WHERE id = :id"),
                         {"h": json.dumps(birlesik, ensure_ascii=False), "id": ilan_id})


def downgrade() -> None:
    op.drop_table("hasar_tercihi")
    op.drop_column("ilanlar", "hasar")
    op.drop_column("ilanlar", "site_hasar")
