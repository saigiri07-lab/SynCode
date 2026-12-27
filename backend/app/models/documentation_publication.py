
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


class DocumentationPublication(Base):
    __tablename__ = "documentation_publications"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    review_id = Column(
        Integer,
        ForeignKey("documentation_reviews.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    actor_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    repository = Column(
        String(255),
        nullable=False,
    )

    branch = Column(
        String(255),
        nullable=False,
    )

    status = Column(
        String(30),
        nullable=False,
        index=True,
    )

    total_files = Column(
        Integer,
        nullable=False,
        default=0,
    )

    successful_files = Column(
        Integer,
        nullable=False,
        default=0,
    )

    failed_files = Column(
        Integer,
        nullable=False,
        default=0,
    )

    error_details = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    completed_at = Column(
        DateTime(timezone=True),
        nullable=True,
    )

    files = relationship(
        "DocumentationPublicationFile",
        back_populates="publication",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DocumentationPublicationFile(Base):
    __tablename__ = "documentation_publication_files"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    publication_id = Column(
        Integer,
        ForeignKey(
            "documentation_publications.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    file_path = Column(
        String(1000),
        nullable=False,
    )

    status = Column(
        String(30),
        nullable=False,
        index=True,
    )

    action = Column(
        String(30),
        nullable=True,
    )

    file_sha = Column(
        String(100),
        nullable=True,
    )

    commit_sha = Column(
        String(100),
        nullable=True,
    )

    commit_url = Column(
        Text,
        nullable=True,
    )

    error_details = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    publication = relationship(
        "DocumentationPublication",
        back_populates="files",
    )
