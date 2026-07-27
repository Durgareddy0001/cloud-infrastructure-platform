"""add GitHub automation fields

Revision ID: c3f47a21d8b0
Revises: b7e1fce0429a
Create Date: 2026-07-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "c3f47a21d8b0"
down_revision: Union[str, Sequence[str], None] = "b7e1fce0429a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "infrastructure_requests",
        sa.Column("github_branch", sa.String(length=255), nullable=True),
    )
    op.add_column(
        "infrastructure_requests",
        sa.Column("github_artifact_path", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "infrastructure_requests",
        sa.Column("pull_request_number", sa.Integer(), nullable=True),
    )
    op.add_column(
        "infrastructure_requests",
        sa.Column("pull_request_url", sa.String(length=500), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("infrastructure_requests", "pull_request_url")
    op.drop_column("infrastructure_requests", "pull_request_number")
    op.drop_column("infrastructure_requests", "github_artifact_path")
    op.drop_column("infrastructure_requests", "github_branch")
