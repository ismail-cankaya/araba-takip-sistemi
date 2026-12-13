"""risk profili sürüm 2: site ve açıklamanın "diğer" kalemleri; profil kart, tercih ve sıralamada kullanılır

Revision ID: 0018
"""

from alembic import op

from app import risk

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    risk.toplu_hesapla(op.get_bind())


def downgrade() -> None:
    pass
