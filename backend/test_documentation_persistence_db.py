
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models import (
    User,
    Project,
    ProjectVersion,
    DocumentationReview,
    DocumentationSuggestion,
)
from app.services.documentation_persistence import (
    save_documentation_analysis,
)


@pytest.fixture
def db():

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    yield session

    session.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_real_documentation_persistence(db):

    user = User(
        username="testuser",
        email="test@example.com",
        hashed_password="test",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Test Project",
        description="Persistence test",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="persistence-test-1",
        source_type="zip",
        storage_path="test/storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    analysis = {
        "code_analysis": {
            "summary": "A function was added.",
            "changed_components": [],
        },
        "documentation_analysis": {
            "summary": "README needs an update.",
            "outdated_documentation": [],
            "missing_documentation": [],
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "existing_content": "Old content",
                "proposed_content": "Updated content",
                "related_code_component": "add",
                "reason": "New function requires documentation.",
                "code_evidence": "def add(a, b): return a + b",
                "consequence_if_not_updated": (
                    "Users may not understand the function."
                ),
            },
            {
                "documentation_file": "API.md",
                "existing_content": "Old API content",
                "proposed_content": "Updated API content",
                "related_code_component": "calculate",
                "reason": "API documentation is outdated.",
                "code_evidence": "def calculate(): pass",
                "consequence_if_not_updated": (
                    "Users may use outdated API information."
                ),
            },
        ],
        "limitations": [],
    }

    review = save_documentation_analysis(
        db=db,
        analysis=analysis,
        project_version_id=version.id,
        created_by_id=user.id,
    )

    # Verify review was saved

    saved_review = (
        db.query(DocumentationReview)
        .filter(
            DocumentationReview.id == review.id
        )
        .first()
    )

    assert saved_review is not None
    assert saved_review.project_version_id == version.id
    assert saved_review.created_by_id == user.id
    assert saved_review.status == "pending"

    # Verify suggestions were saved

    saved_suggestions = (
        db.query(DocumentationSuggestion)
        .filter(
            DocumentationSuggestion.review_id == review.id
        )
        .all()
    )

    assert len(saved_suggestions) == 2

    assert saved_suggestions[0].documentation_file in {
        "README.md",
        "API.md",
    }

    assert all(
        suggestion.status == "pending"
        for suggestion in saved_suggestions
    )

    # Verify ORM relationship

    assert len(saved_review.suggestions) == 2

    # Verify project-version relationship

    assert saved_review.project_version.id == version.id
