"""Update GitHub connections for GitHub App

Revision ID: 8d670ec02dd8
Revises:
Create Date: 2026-12-22 15:36:58.260809
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "8d670ec02dd8"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Replace the old GitHub OAuth schema with GitHub App fields."""

    connection = op.get_bind()

    existing_connections = connection.execute(
        sa.text("SELECT COUNT(*) FROM github_connections")
    ).scalar_one()

    if existing_connections:
        raise RuntimeError(
            "Cannot migrate github_connections because existing "
            "OAuth records need to be handled first."
        )

    op.add_column(
        "github_connections",
        sa.Column("installation_id", sa.Integer(), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("account_id", sa.Integer(), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("account_login", sa.String(length=100), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("account_type", sa.String(length=50), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("repository_selection", sa.String(length=50), nullable=False),
    )

    op.drop_constraint(
        "uq_github_connections_github_user_id",
        "github_connections",
        type_="unique",
    )

    op.drop_index(
        "ix_github_connections_user_id",
        table_name="github_connections",
    )

    op.create_index(
        "ix_github_connections_user_id",
        "github_connections",
        ["user_id"],
        unique=False,
    )

    op.create_unique_constraint(
        "uq_github_connections_installation_id",
        "github_connections",
        ["installation_id"],
    )

    op.drop_column("github_connections", "github_username")
    op.drop_column("github_connections", "scopes")
    op.drop_column("github_connections", "encrypted_access_token")
    op.drop_column("github_connections", "token_type")
    op.drop_column("github_connections", "github_user_id")


def downgrade() -> None:
    """Restore the old schema only when no GitHub App records exist."""

    connection = op.get_bind()

    existing_connections = connection.execute(
        sa.text("SELECT COUNT(*) FROM github_connections")
    ).scalar_one()

    if existing_connections:
        raise RuntimeError(
            "Cannot downgrade while GitHub App connections exist. "
            "Their installation information cannot be converted "
            "back into OAuth credentials."
        )

    op.add_column(
        "github_connections",
        sa.Column("github_user_id", sa.String(length=100), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("token_type", sa.String(length=50), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("encrypted_access_token", sa.Text(), nullable=False),
    )

    op.add_column(
        "github_connections",
        sa.Column("scopes", sa.String(length=1000), nullable=True),
    )

    op.add_column(
        "github_connections",
        sa.Column("github_username", sa.String(length=100), nullable=False),
    )

    op.drop_constraint(
        "uq_github_connections_installation_id",
        "github_connections",
        type_="unique",
    )

    op.drop_index(
        "ix_github_connections_user_id",
        table_name="github_connections",
    )

    op.create_index(
        "ix_github_connections_user_id",
        "github_connections",
        ["user_id"],
        unique=True,
    )

    op.create_unique_constraint(
        "uq_github_connections_github_user_id",
        "github_connections",
        ["github_user_id"],
    )

    op.drop_column("github_connections", "repository_selection")
    op.drop_column("github_connections", "account_type")
    op.drop_column("github_connections", "account_login")
    op.drop_column("github_connections", "account_id")
    op.drop_column("github_connections", "installation_id")
