"""Initial ElevatorFix schema.

Builds the schema by calling Base.metadata.create_all() against the current
ORM models — not a frozen historical snapshot. See CLAUDE.md's migrations
section for what that means for later migrations.

Revision ID: 001_initial
Revises:
Create Date: 2026-08-20
"""

from alembic import op

from app.database.base import Base
from app.models import load_models

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    load_models()
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    load_models()
    Base.metadata.drop_all(bind=op.get_bind())
