
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.db import Base


class DocumentationSuggestion(Base):
    __tablename__ = "documentation_suggestions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    review_id = Column(
        Integer,
        ForeignKey(
            "documentation_reviews.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    # Program source file that supports this suggestion.
    # Nullable to preserve compatibility with older suggestions.
    source_file = Column(
        String(1000),
        nullable=True
    )

    # Documentation file that needs to be updated.
    documentation_file = Column(
        String(1000),
        nullable=False
    )

    existing_content = Column(
        Text,
        nullable=True
    )

    proposed_content = Column(
        Text,
        nullable=False
    )

    related_code_component = Column(
        String(500),
        nullable=True
    )

    reason = Column(
        Text,
        nullable=False
    )

    code_evidence = Column(
        Text,
        nullable=True
    )

    consequence_if_not_updated = Column(
        Text,
        nullable=True
    )

    status = Column(
        String(30),
        nullable=False,
        default="pending",
        index=True
    )

    validation_status = Column(
        String(30),
        nullable=False,
        default="not_checked"
    )

    validation_details = Column(
        Text,
        nullable=True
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

    review = relationship(
        "DocumentationReview",
        back_populates="suggestions"
    )
