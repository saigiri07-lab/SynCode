"""Add analysis_details to documentation_reviews.

Revision ID: d7e8f2a91c40
Revises: c4a91f7b2d30
"""

from alembic import op
import sqlalchemy as sa


# Revision identifiers
revision = "d7e8f2a91c40"
down_revision = "c4a91f7b2d30"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "documentation_reviews",
        sa.Column("analysis_details", sa.JSON(), nullable=True),
    )


def downgrade():
    op.drop_column(
        "documentation_reviews",
        "analysis_details",
    )