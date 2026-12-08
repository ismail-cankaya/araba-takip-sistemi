"""web push abonelikleri ve sistem anahtarları

Revision ID: 0005
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sistem_anahtarlari",
        sa.Column("ad", sa.String(50), primary_key=True),
        sa.Column("deger", sa.Text, nullable=False),
    )
    op.create_table(
        "push_abonelikleri",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("endpoint", sa.Text, nullable=False, unique=True),
        sa.Column("p256dh", sa.String(200), nullable=False),
        sa.Column("auth", sa.String(100), nullable=False),
        sa.Column("zaman", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("push_abonelikleri")
    op.drop_table("sistem_anahtarlari")
