"""hasar: birleşik sonucu güncel kurallarla yeniden hesapla (kaporta dışı kalemler "diğer"e girmez)

Revision ID: 0011
"""

import json

import sqlalchemy as sa
from alembic import op

from app import hasar

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None


def upgrade() -> None:
    baglanti = op.get_bind()
    satirlar = baglanti.execute(sa.text(
        "SELECT i.id, i.site_hasar, d.alanlar FROM ilanlar i LEFT JOIN ilan_detaylari d ON d.ilan_id = i.id "
        "WHERE i.site_hasar IS NOT NULL OR d.ilan_id IS NOT NULL")).all()
    for ilan_id, site, alanlar in satirlar:
        birlesik = hasar.birlestir(site, alanlar)
        baglanti.execute(sa.text("UPDATE ilanlar SET hasar = CAST(:h AS jsonb) WHERE id = :id"),
                         {"h": json.dumps(birlesik, ensure_ascii=False), "id": ilan_id})


def downgrade() -> None:
    pass
