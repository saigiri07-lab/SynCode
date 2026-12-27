
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.db import Base


class ProjectVersion(Base):
    __tablename__ = "project_versions"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    version_number = Column(
        Integer,
        nullable=False
    )

    upload_id = Column(
        String(100),
        unique=True,
        nullable=False
    )

    source_type = Column(
        String(20),
        nullable=False
    )

    storage_path = Column(
        String(1000),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    project = relationship(
        "Project",
        back_populates="versions"
    )
    
    documentation_reviews = relationship(
      "DocumentationReview",
       back_populates="project_version",
       passive_deletes="all"
    )