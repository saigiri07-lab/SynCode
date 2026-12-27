
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from app.database.db import Base


class GitHubConnection(Base):
    __tablename__ = "github_connections"

    __table_args__ = (
        UniqueConstraint(
            "installation_id",
            name="uq_github_connections_installation_id"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    installation_id = Column(
        Integer,
        nullable=False
    )

    account_id = Column(
        Integer,
        nullable=False
    )

    account_login = Column(
        String(100),
        nullable=False
    )

    account_type = Column(
        String(50),
        nullable=False
    )

    repository_selection = Column(
        String(50),
        nullable=False
    )

    connected_at = Column(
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
