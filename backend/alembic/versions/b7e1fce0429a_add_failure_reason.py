"""add provisioning failure reason

Revision ID: b7e1fce0429a
Revises: ac68143506af
Create Date: 2026-07-17
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "b7e1fce0429a"
down_revision: Union[str, Sequence[str], None] = "ac68143506af"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "infrastructure_requests",
        sa.Column("failure_reason", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("infrastructure_requests", "failure_reason")
