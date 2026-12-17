"""create runs table

Revision ID: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "runs",
        sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("dataset", sa.String(255), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("rows_ok", sa.Integer),
        sa.Column("rows_bad", sa.Integer),
        sa.Column("campaigns", sa.Integer),
        sa.Column("seconds", sa.Float),
        sa.Column("top_ctr", sa.JSON),
        sa.Column("top_cpa", sa.JSON),
        sa.Column("bad_samples", sa.JSON),
        sa.Column("error", sa.Text),
    )
    op.create_index("ix_runs_status", "runs", ["status"])
    op.create_index("ix_runs_created_at", "runs", ["created_at"])


def downgrade() -> None:
    op.drop_table("runs")
