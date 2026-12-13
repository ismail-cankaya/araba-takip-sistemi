"""hasar: kaynaklar birbirinin hasarını silmez; eski açıklama analizlerinin güvenilmez alanları bilinmiyor sayılır

Sürüm 2'den önceki açıklama analizlerinde model, parça geçmeyen metinler için boş liste döndürüyordu ve birleştirme
bunu "boyasız/değişensiz" sayıp sitedeki boyalı/değişen parçaları siliyordu. Birleşik hasar yeni kurallarla yeniden
hesaplanır; ham metin saklanmadığından eski analizler ancak ilan yeniden tarandığında tamamen yenilenir.

Revision ID: 0014
"""

import json

import sqlalchemy as sa
from alembic import op

from app import hasar

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    baglanti = op.get_bind()
    satirlar = baglanti.execute(sa.text(
        "SELECT i.id, i.site_hasar, d.alanlar FROM ilanlar i LEFT JOIN ilan_detaylari d ON d.ilan_id = i.id "
        "WHERE i.site_hasar IS NOT NULL OR d.ilan_id IS NOT NULL")).all()
    for ilan_id, site, alanlar in satirlar:
        birlesik = hasar.birlestir(site, hasar.aciklama_girdisi(alanlar))
        baglanti.execute(sa.text("UPDATE ilanlar SET hasar = CAST(:h AS jsonb) WHERE id = :id"),
                         {"h": json.dumps(birlesik, ensure_ascii=False), "id": ilan_id})


def downgrade() -> None:
    pass
