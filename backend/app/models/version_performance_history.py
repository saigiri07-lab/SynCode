from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    JSON,
)
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.db import Base


class VersionPerformanceHistory(Base):
    __tablename__ = "version_performance_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    project_version_id = Column(
        Integer,
        ForeignKey("project_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    measurement_type = Column(
        String(100),
        nullable=False,
        default="repository_analysis_pipeline",
    )

    repeats = Column(
        Integer,
        nullable=False,
    )

    warmup_runs = Column(
        Integer,
        nullable=False,
    )

    total_files = Column(
        Integer,
        nullable=False,
        default=0,
    )

    total_errors = Column(
        Integer,
        nullable=False,
        default=0,
    )

    execution_times_ms = Column(
        JSON,
        nullable=False,
    )

    average_execution_time_ms = Column(
        Float,
        nullable=False,
    )

    median_execution_time_ms = Column(
        Float,
        nullable=False,
    )

    minimum_execution_time_ms = Column(
        Float,
        nullable=False,
    )

    maximum_execution_time_ms = Column(
        Float,
        nullable=False,
    )

    peak_traced_memory_bytes = Column(
        BigInteger,
        nullable=True,
    )

    memory_measurement_available = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    application_code_executed = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    project_version = relationship(
        "ProjectVersion",
        backref="performance_history",
    )