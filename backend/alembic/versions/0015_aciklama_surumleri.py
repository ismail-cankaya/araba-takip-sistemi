"""aciklama_surumleri: açıklamanın ham metni ve yapay zekâ özeti; ilan_detaylari.bulgular: alıntılı bulgular

Revision ID: 0015
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "aciklama_surumleri",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ilan_id", sa.Integer, sa.ForeignKey("ilanlar.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("metin_ozeti", sa.String(64), nullable=False),
        sa.Column("ham_metin", sa.Text, nullable=False),
        sa.Column("ai_ozet", sa.Text),
        sa.Column("ai_ozet_kaynak", sa.String(100)),
        sa.Column("ai_ozet_zamani", sa.DateTime(timezone=True)),
        sa.Column("ilk_gorulme", sa.DateTime(timezone=True), nullable=False),
        sa.Column("son_gorulme", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("ilan_id", "metin_ozeti"),
    )
    op.add_column("ilan_detaylari", sa.Column("bulgular", JSONB))


def downgrade() -> None:
    op.drop_column("ilan_detaylari", "bulgular")
    op.drop_table("aciklama_surumleri")
