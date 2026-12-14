"""risk profili: kaynak kaynak birleşik risk (site, açıklama, ekspertiz ve tramer görseli)

Mevcut ilanlar için profil saklanan verilerden hesaplanır.

Revision ID: 0017
"""

import json

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

from app import risk

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ilanlar", sa.Column("risk", JSONB, nullable=True))
    baglanti = op.get_bind()
    belgeler: dict[int, tuple[list, list]] = {}
    for ilan_id, sinif, okuma in baglanti.execute(sa.text(
            "SELECT ilan_id, sinif, okuma FROM ilan_fotograflari WHERE durum = 'tamam' AND okuma IS NOT NULL "
            "AND sinif IN ('ekspertiz_raporu', 'tramer_ekrani')")).all():
        eks, tra = belgeler.setdefault(ilan_id, ([], []))
        (eks if sinif == "ekspertiz_raporu" else tra).append(okuma)
    satirlar = baglanti.execute(sa.text(
        "SELECT i.id, i.site_hasar, d.alanlar, d.bulgular FROM ilanlar i "
        "LEFT JOIN ilan_detaylari d ON d.ilan_id = i.id")).all()
    for ilan_id, site, alanlar, bulgular in satirlar:
        eks, tra = belgeler.get(ilan_id, ([], []))
        profil = risk.hesapla(site, alanlar, bulgular, eks, tra)
        if profil is not None:
            baglanti.execute(sa.text("UPDATE ilanlar SET risk = CAST(:r AS jsonb) WHERE id = :id"),
                             {"r": json.dumps(profil, ensure_ascii=False), "id": ilan_id})


def downgrade() -> None:
    op.drop_column("ilanlar", "risk")
