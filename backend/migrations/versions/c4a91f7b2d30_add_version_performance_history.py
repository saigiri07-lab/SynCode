"""Add version performance history

Revision ID: c4a91f7b2d30
Revises: 8d670ec02dd8
Create Date: 2026-12-22
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4a91f7b2d30"

down_revision: Union[str, Sequence[str], None] = "8d670ec02dd8"

branch_labels: Union[str, Sequence[str], None] = None

depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "version_performance_history",

        sa.Column(
            "id",
            sa.Integer(),
            primary_key=True,
            nullable=False,
        ),

        sa.Column(
            "project_version_id",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "measurement_type",
            sa.String(length=100),
            nullable=False,
        ),

        sa.Column(
            "repeats",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "warmup_runs",
            sa.Integer(),
            nullable=False,
        ),

        sa.Column(
            "total_files",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),

        sa.Column(
            "total_errors",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),

        sa.Column(
            "execution_times_ms",
            sa.JSON(),
            nullable=False,
        ),

        sa.Column(
            "average_execution_time_ms",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "median_execution_time_ms",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "minimum_execution_time_ms",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "maximum_execution_time_ms",
            sa.Float(),
            nullable=False,
        ),

        sa.Column(
            "peak_traced_memory_bytes",
            sa.BigInteger(),
            nullable=True,
        ),

        sa.Column(
            "memory_measurement_available",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),

        sa.Column(
            "application_code_executed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),

        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),

        sa.ForeignKeyConstraint(
            ["project_version_id"],
            ["project_versions.id"],
            ondelete="CASCADE",
        ),
    )

    op.create_index(
        "ix_version_performance_history_id",
        "version_performance_history",
        ["id"],
        unique=False,
    )

    op.create_index(
        "ix_version_performance_history_project_version_id",
        "version_performance_history",
        ["project_version_id"],
        unique=False,
    )

    op.create_index(
        "ix_version_performance_history_created_at",
        "version_performance_history",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_version_performance_history_created_at",
        table_name="version_performance_history",
    )

    op.drop_index(
        "ix_version_performance_history_project_version_id",
        table_name="version_performance_history",
    )

    op.drop_index(
        "ix_version_performance_history_id",
        table_name="version_performance_history",
    )

    op.drop_table("version_performance_history")