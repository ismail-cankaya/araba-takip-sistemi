"""ilanlar.detay_zamani: detay sayfasının en son başarıyla tarandığı an (boşsa detay eksik)

Önceden detayı alınmış ilanlar, açıklama analizi ya da sitenin hasar bölümü zamanından işaretlenir.

Revision ID: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("ilanlar", sa.Column("detay_zamani", sa.DateTime(timezone=True), nullable=True))
    op.execute("""
        UPDATE ilanlar i SET detay_zamani = GREATEST(
            (SELECT d.zaman FROM ilan_detaylari d WHERE d.ilan_id = i.id),
            CAST(i.site_hasar->>'zaman' AS timestamptz))
        WHERE EXISTS (SELECT 1 FROM ilan_detaylari d WHERE d.ilan_id = i.id)
           OR i.site_hasar->>'zaman' IS NOT NULL
    """)


def downgrade() -> None:
    op.drop_column("ilanlar", "detay_zamani")
