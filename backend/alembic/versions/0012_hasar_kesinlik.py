"""hasar: kesin olmayan (yalnızca kural) analizde site esas; bakım kalemleri siteyi silmez — yeniden hesapla

Revision ID: 0012
"""

import json

import sqlalchemy as sa
from alembic import op

from app import hasar

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    baglanti = op.get_bind()
    satirlar = baglanti.execute(sa.text(
        "SELECT i.id, i.site_hasar, d.alanlar, d.durum FROM ilanlar i "
        "LEFT JOIN ilan_detaylari d ON d.ilan_id = i.id "
        "WHERE i.site_hasar IS NOT NULL OR d.ilan_id IS NOT NULL")).all()
    for ilan_id, site, alanlar, durum in satirlar:
        birlesik = hasar.birlestir(site, alanlar, esas=durum is None or durum == "tamam")
        baglanti.execute(sa.text("UPDATE ilanlar SET hasar = CAST(:h AS jsonb) WHERE id = :id"),
                         {"h": json.dumps(birlesik, ensure_ascii=False), "id": ilan_id})


def downgrade() -> None:
    pass
