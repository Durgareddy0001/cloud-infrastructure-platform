"""add Jira integration fields

Revision ID: d91e62a073bf
Revises: c3f47a21d8b0
Create Date: 2026-07-27
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "d91e62a073bf"
down_revision: Union[str, Sequence[str], None] = "c3f47a21d8b0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "infrastructure_requests",
        sa.Column("jira_issue_key", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "infrastructure_requests",
        sa.Column("jira_issue_url", sa.String(length=500), nullable=True),
    )
    op.create_index(
        "ix_infrastructure_requests_jira_issue_key",
        "infrastructure_requests",
        ["jira_issue_key"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_infrastructure_requests_jira_issue_key",
        table_name="infrastructure_requests",
    )
    op.drop_column("infrastructure_requests", "jira_issue_url")
    op.drop_column("infrastructure_requests", "jira_issue_key")
