"""add ai_provider_settings and pgvector

Revision ID: c3f9a1b2e4d5
Revises: b2d2f320a0e7
Create Date: 2026-11-27 12:55:00.000000
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3f9a1b2e4d5"
down_revision: Union[str, Sequence[str], None] = "b2d2f320a0e7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    inspector = sa.inspect(bind)
    if "ai_provider_settings" not in inspector.get_table_names():
        op.create_table(
            "ai_provider_settings",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("provider_id", sa.String(length=50), nullable=False),
            sa.Column("display_name", sa.String(length=100), nullable=False),
            sa.Column("default_model", sa.String(length=120), nullable=False),
            sa.Column("priority", sa.Integer(), nullable=False, server_default="99"),
            sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("supports_vision", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("is_local", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("base_url", sa.String(length=255), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_ai_provider_settings_id", "ai_provider_settings", ["id"], unique=False)
        op.create_index("ix_ai_provider_settings_provider_id", "ai_provider_settings", ["provider_id"], unique=True)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    if "ai_provider_settings" in inspector.get_table_names():
        op.drop_index("ix_ai_provider_settings_provider_id", table_name="ai_provider_settings")
        op.drop_index("ix_ai_provider_settings_id", table_name="ai_provider_settings")
        op.drop_table("ai_provider_settings")
