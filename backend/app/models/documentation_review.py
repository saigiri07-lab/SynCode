
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.db import Base


class DocumentationReview(Base):
    __tablename__ = "documentation_reviews"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    project_version_id = Column(
        Integer,
        ForeignKey("project_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    created_by_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    title = Column(
        String(255),
        nullable=False
    )

    analysis_summary = Column(
        Text,
        nullable=True
    )

    # Preserve the complete AI documentation analysis,
    # including outdated and missing documentation findings
    # and analysis limitations.
    analysis_details = Column(
        JSON,
        nullable=True
    )

    status = Column(
        String(30),
        nullable=False,
        default="pending",
        index=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    project_version = relationship(
        "ProjectVersion",
        back_populates="documentation_reviews"
    )

    suggestions = relationship(
        "DocumentationSuggestion",
        back_populates="review",
        passive_deletes="all"
    )

    created_by = relationship(
        "User",
        backref="documentation_reviews"
    )
