
import pytest

from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base, get_db
from app.main import app
from app.models import (
    User,
    Project,
    ProjectVersion,
)
from app.security.authentication import get_current_user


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
def ai_api_setup():

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="performance_user1",
        email="performance_user1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="performance_user2",
        email="performance_user2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="Performance Test Project",
        description="Performance API integration test",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="performance-test-upload",
        source_type="zip",
        storage_path="test/current-storage",
    )

    db.add(version)
    db.commit()
    db.refresh(version)

    current_user = {"user": user1}

    def override_get_db():
        yield db

    def override_get_current_user():
        return current_user["user"]

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "user1": user1,
        "user2": user2,
        "version": version,
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def repository_analysis_result():

    return {
        "analysis": {
            "code_analysis": {
                "summary": "An add function was added.",
                "changed_components": [],
            },
            "documentation_analysis": {
                "summary": "README requires an update.",
                "outdated_documentation": [],
                "missing_documentation": [],
            },
            "suggested_updates": [
                {
                    "documentation_file": "README.md",
                    "existing_content": "Old content",
                    "proposed_content": (
                        "The add function returns a sum."
                    ),
                    "related_code_component": "add",
                    "reason": "The function needs documentation.",
                    "code_evidence": (
                        "def add(a, b): return a + b"
                    ),
                    "consequence_if_not_updated": (
                        "Users may not understand the function."
                    ),
                }
            ],
            "limitations": [],
        },
        "changed_components": ["add"],
        "impact_analysis": {
            "affected_components": ["add"],
        },
        "documentation_impact": {
            "outdated_files": ["README.md"],
        },
        "documentation_impact_graph": {
            "nodes": [],
            "edges": [],
        },
        "performance_analysis": None,
    }


def test_initial_repository_analysis_exposes_performance_field(
    ai_api_setup,
    repository_analysis_result,
):

    client = ai_api_setup["client"]
    version = ai_api_setup["version"]

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=repository_analysis_result,
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 201

    data = response.json()

    assert data["analysis_mode"] == "initial_analysis"
    assert data["version_id"] == version.id
    assert data["previous_version_id"] is None
    assert "performance_analysis" in data
    assert data["performance_analysis"] is None

    mock_analysis.assert_called_once_with(
        version.storage_path,
        None,
    )


def test_version_comparison_exposes_performance_results(
    ai_api_setup,
    repository_analysis_result,
):

    client = ai_api_setup["client"]
    db = ai_api_setup["db"]
    version = ai_api_setup["version"]

    previous_version = ProjectVersion(
        project_id=version.project_id,
        version_number=0,
        upload_id="previous-performance-test-upload",
        source_type="zip",
        storage_path="test/previous-storage",
    )

    db.add(previous_version)
    db.commit()
    db.refresh(previous_version)

    previous_performance = {
        "measurement_type": "repository_analysis_pipeline",
        "repeats": 2,
        "warmup_runs": 1,
        "total_files": 4,
        "total_errors": 0,
        "execution_times_ms": [12.0, 13.0],
        "average_execution_time_ms": 12.5,
        "median_execution_time_ms": 12.5,
        "minimum_execution_time_ms": 12.0,
        "maximum_execution_time_ms": 13.0,
        "peak_traced_memory_bytes": 1024,
        "memory_measurement_available": True,
    }

    current_performance = {
        "measurement_type": "repository_analysis_pipeline",
        "repeats": 3,
        "warmup_runs": 1,
        "total_files": 5,
        "total_errors": 0,
        "execution_times_ms": [14.0, 15.0, 16.0],
        "average_execution_time_ms": 15.0,
        "median_execution_time_ms": 15.0,
        "minimum_execution_time_ms": 14.0,
        "maximum_execution_time_ms": 16.0,
        "peak_traced_memory_bytes": 1280,
        "memory_measurement_available": True,
    }

    performance_result = {
        "success": True,
        "measurement_type": "repository_analysis_pipeline",
        "previous_version": previous_performance,
        "current_version": current_performance,
        "comparison": {
            "execution_time": {
                "status": "regression",
                "change_percent": 20.0,
            },
            "memory": {
                "status": "regression",
                "change_percent": 25.0,
            },
            "overall_status": "regression",
        },
    }

    result = {
        **repository_analysis_result,
        "performance_analysis": performance_result,
    }

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=result,
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{version.id}/analyze-repository"
        )

    assert response.status_code == 201

    data = response.json()

    assert data["analysis_mode"] == "version_comparison"
    assert data["version_id"] == version.id
    assert data["previous_version_id"] == previous_version.id
    assert data["performance_analysis"] == performance_result

    mock_analysis.assert_called_once_with(
        version.storage_path,
        previous_version.storage_path,
    )


def test_repository_analysis_rejects_another_users_version(
    ai_api_setup,
):

    client = ai_api_setup["client"]
    db = ai_api_setup["db"]
    user2 = ai_api_setup["user2"]

    other_project = Project(
        name="Another User Project",
        description="Ownership test",
        source_type="zip",
        owner_id=user2.id,
    )

    db.add(other_project)
    db.commit()
    db.refresh(other_project)

    other_version = ProjectVersion(
        project_id=other_project.id,
        version_number=1,
        upload_id="another-user-performance-upload",
        source_type="zip",
        storage_path="test/another-user-storage",
    )

    db.add(other_version)
    db.commit()
    db.refresh(other_version)

    with patch(
        "app.api.documentation.analyze_repository_documentation"
    ) as mock_analysis:

        response = client.post(
            f"/documentation/versions/{other_version.id}/analyze-repository"
        )

    assert response.status_code == 404
    mock_analysis.assert_not_called()
