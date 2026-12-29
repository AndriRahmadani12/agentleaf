"""add document kind

Revision ID: 0003
Revises: 0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

OLD_UNIQUE = "documents_agent_id_thread_id_title_key"
NEW_UNIQUE = "documents_agent_id_thread_id_title_kind_key"


def upgrade() -> None:
    op.add_column("documents", sa.Column("kind", sa.String(20), server_default="markdown", nullable=False))
    op.drop_constraint(OLD_UNIQUE, "documents", type_="unique")
    op.create_unique_constraint(NEW_UNIQUE, "documents", ["agent_id", "thread_id", "title", "kind"])


def downgrade() -> None:
    op.execute("DELETE FROM documents WHERE kind <> 'markdown'")
    op.drop_constraint(NEW_UNIQUE, "documents", type_="unique")
    op.create_unique_constraint(OLD_UNIQUE, "documents", ["agent_id", "thread_id", "title"])
    op.drop_column("documents", "kind")
