
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models import (
    User,
    Project,
    ProjectVersion,
    DocumentationSuggestion,
)
from app.models.documentation_suggestion_history import (
    DocumentationSuggestionHistory,
)
from app.services.documentation_persistence import (
    save_documentation_analysis,
)


@pytest.fixture
def persistence_setup():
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
    db = TestingSessionLocal()

    user = User(
        username="persistence_user",
        email="persistence@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Persistence Test Project",
        description="Testing persistence",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="persistence-test",
        source_type="zip",
        storage_path="test/persistence",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    yield {
        "db": db,
        "user": user,
        "version": version,
    }

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def make_analysis(component, evidence):
    return {
        "documentation_analysis": {
            "summary": "Documentation review summary"
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "proposed_content": "Updated function documentation",
                "reason": "The function behaviour needs documentation",
                "related_code_component": component,
                "code_evidence": evidence,
            }
        ],
    }


def test_manual_analysis_is_unverifiable(persistence_setup):
    db = persistence_setup["db"]

    review = save_documentation_analysis(
        db=db,
        analysis=make_analysis(
            "calculate_total",
            "return total",
        ),
        project_version_id=persistence_setup["version"].id,
        created_by_id=persistence_setup["user"].id,
    )

    suggestion = review.suggestions[0]

    assert suggestion.validation_status == "unverifiable"
    assert "Repository source was not available" in (
        suggestion.validation_details
    )


def test_repository_analysis_verifies_matching_evidence(
    persistence_setup,
    tmp_path,
):
    db = persistence_setup["db"]

    source_file = tmp_path / "calculator.py"
    source_file.write_text(
        "def calculate_total(items):\n"
        "    total = sum(items)\n"
        "    return total\n",
        encoding="utf-8",
    )

    review = save_documentation_analysis(
        db=db,
        analysis=make_analysis(
            "calculate_total",
            "total = sum(items)",
        ),
        project_version_id=persistence_setup["version"].id,
        created_by_id=persistence_setup["user"].id,
        repository_path=str(tmp_path),
    )

    suggestion = review.suggestions[0]

    assert suggestion.validation_status == "verified"
    assert "calculator.py" in suggestion.validation_details


def test_repository_analysis_marks_missing_component_unsupported(
    persistence_setup,
    tmp_path,
):
    db = persistence_setup["db"]

    (tmp_path / "calculator.py").write_text(
        "def calculate_total(items):\n"
        "    return sum(items)\n",
        encoding="utf-8",
    )

    review = save_documentation_analysis(
        db=db,
        analysis=make_analysis(
            "missing_function",
            "return total",
        ),
        project_version_id=persistence_setup["version"].id,
        created_by_id=persistence_setup["user"].id,
        repository_path=str(tmp_path),
    )

    suggestion = review.suggestions[0]

    assert suggestion.validation_status == "unsupported"


def test_repository_analysis_without_evidence_is_partial(
    persistence_setup,
    tmp_path,
):
    db = persistence_setup["db"]

    (tmp_path / "calculator.py").write_text(
        "def calculate_total(items):\n"
        "    return sum(items)\n",
        encoding="utf-8",
    )

    review = save_documentation_analysis(
        db=db,
        analysis=make_analysis(
            "calculate_total",
            None,
        ),
        project_version_id=persistence_setup["version"].id,
        created_by_id=persistence_setup["user"].id,
        repository_path=str(tmp_path),
    )

    suggestion = review.suggestions[0]

    assert suggestion.validation_status == "partially_supported"


def test_creation_event_is_recorded(
    persistence_setup,
    tmp_path,
):
    db = persistence_setup["db"]

    (tmp_path / "calculator.py").write_text(
        "def calculate_total(items):\n"
        "    return sum(items)\n",
        encoding="utf-8",
    )

    review = save_documentation_analysis(
        db=db,
        analysis=make_analysis(
            "calculate_total",
            "return sum(items)",
        ),
        project_version_id=persistence_setup["version"].id,
        created_by_id=persistence_setup["user"].id,
        repository_path=str(tmp_path),
    )

    suggestion = review.suggestions[0]

    event = (
        db.query(DocumentationSuggestionHistory)
        .filter(
            DocumentationSuggestionHistory.suggestion_id
            == suggestion.id
        )
        .one()
    )

    assert event.event_type == "created"
    assert event.actor_id == persistence_setup["user"].id
    assert event.new_content == suggestion.proposed_content


def test_failed_persistence_rolls_back_review(
    persistence_setup,
):
    db = persistence_setup["db"]

    analysis = {
        "documentation_analysis": {
            "summary": "Should roll back"
        },
        "suggested_updates": [
            {
                "documentation_file": "README.md",
                "proposed_content": "Valid suggestion",
                "reason": "Valid reason",
            },
            {
                "documentation_file": "README.md",
                "proposed_content": "",
                "reason": "Invalid suggestion",
            },
        ],
    }

    with pytest.raises(ValueError):
        save_documentation_analysis(
            db=db,
            analysis=analysis,
            project_version_id=persistence_setup["version"].id,
            created_by_id=persistence_setup["user"].id,
        )

    assert db.query(DocumentationSuggestion).count() == 0
