from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
)
from sqlalchemy.sql import func

from app.database.db import Base


class DocumentationSuggestionHistory(Base):
    __tablename__ = "documentation_suggestion_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    suggestion_id = Column(
        Integer,
        ForeignKey(
            "documentation_suggestions.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    actor_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    event_type = Column(
        String(40),
        nullable=False,
        index=True,
    )

    previous_content = Column(
        Text,
        nullable=True,
    )

    new_content = Column(
        Text,
        nullable=True,
    )

    details = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )