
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
from app.services.documentation_export import (
    get_approved_documentation,
)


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


@pytest.fixture
def export_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user = User(
        username="exportuser",
        email="exportuser@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Export Test Project",
        description="Testing documentation export",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="export-test-upload",
        source_type="zip",
        storage_path="test/storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    review = DocumentationReview(
        project_version_id=version.id,
        created_by_id=user.id,
        title="Export Test Review",
        analysis_summary="Testing approved documentation",
        status="pending",
    )

    db.add(review)
    db.commit()
    db.refresh(review)

    db.add_all([
        DocumentationSuggestion(
            review_id=review.id,
            documentation_file="README.md",
            proposed_content="Updated README",
            reason="README needs updating",
            status="approved",
        ),
        DocumentationSuggestion(
            review_id=review.id,
            documentation_file="API.md",
            proposed_content="Updated API documentation",
            reason="API documentation needs updating",
            status="pending",
        ),
        DocumentationSuggestion(
            review_id=review.id,
            documentation_file="INSTALLATION.md",
            proposed_content="Updated installation guide",
            reason="Installation guide needs updating",
            status="rejected",
        ),
    ])

    db.commit()

    yield {
        "db": db,
        "review": review,
    }

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_export_only_approved_suggestions(export_setup):

    db = export_setup["db"]
    review = export_setup["review"]

    result = get_approved_documentation(
        db=db,
        review_id=review.id,
    )

    assert len(result) == 1

    assert result[0]["documentation_file"] == "README.md"
    assert result[0]["content"] == "Updated README"


def test_pending_suggestions_are_excluded(export_setup):

    db = export_setup["db"]
    review = export_setup["review"]

    result = get_approved_documentation(
        db=db,
        review_id=review.id,
    )

    exported_files = [
        item["documentation_file"]
        for item in result
    ]

    assert "API.md" not in exported_files


def test_rejected_suggestions_are_excluded(export_setup):

    db = export_setup["db"]
    review = export_setup["review"]

    result = get_approved_documentation(
        db=db,
        review_id=review.id,
    )

    exported_files = [
        item["documentation_file"]
        for item in result
    ]

    assert "INSTALLATION.md" not in exported_files


def test_empty_review_returns_empty_list(export_setup):

    db = export_setup["db"]
    review = export_setup["review"]

    empty_review = DocumentationReview(
        project_version_id=review.project_version_id,
        created_by_id=review.created_by_id,
        title="Empty Review",
        analysis_summary="No suggestions",
        status="pending",
    )

    db.add(empty_review)
    db.commit()
    db.refresh(empty_review)

    result = get_approved_documentation(
        db=db,
        review_id=empty_review.id,
    )

    assert result == []
