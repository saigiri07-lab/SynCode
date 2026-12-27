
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
    VersionPerformanceHistory,
    DocumentationReview,
)
from app.security.authentication import get_current_user


@pytest.fixture
def performance_api_setup(tmp_path):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    testing_session = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    db = testing_session()

    user = User(
        username="performance_api_user",
        email="performance_api_user@example.com",
        hashed_password="test_password_hash",
        is_active=True,
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Performance API Project",
        description="Performance history integration test",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    previous_path = tmp_path / "previous_repository"
    current_path = tmp_path / "current_repository"

    previous_path.mkdir()
    current_path.mkdir()

    previous_version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="performance-api-upload-1",
        source_type="zip",
        storage_path=str(previous_path),
    )

    current_version = ProjectVersion(
        project_id=project.id,
        version_number=2,
        upload_id="performance-api-upload-2",
        source_type="zip",
        storage_path=str(current_path),
    )

    db.add_all([previous_version, current_version])
    db.commit()

    db.refresh(previous_version)
    db.refresh(current_version)

    def override_get_db():
        yield db

    def override_get_current_user():
        return user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = (
        override_get_current_user
    )

    client = TestClient(app)

    yield {
        "client": client,
        "db": db,
        "user": user,
        "project": project,
        "previous_version": previous_version,
        "current_version": current_version,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def benchmark_data():
    return {
        "repository_path": "test_repository",
        "measurement_type": "repository_analysis_pipeline",
        "application_code_executed": False,
        "repeats": 5,
        "warmup_runs": 1,
        "total_files": 10,
        "total_errors": 0,
        "execution_times_ms": [
            4.1,
            4.2,
            4.3,
            4.4,
            4.5,
        ],
        "average_execution_time_ms": 4.3,
        "median_execution_time_ms": 4.3,
        "minimum_execution_time_ms": 4.1,
        "maximum_execution_time_ms": 4.5,
        "peak_traced_memory_bytes": 150000,
        "memory_measurement_available": True,
    }


@pytest.fixture
def fake_repository_result(benchmark_data):
    previous_performance = {
        **benchmark_data,
        "median_execution_time_ms": 4.3,
    }

    current_performance = {
        **benchmark_data,
        "median_execution_time_ms": 5.1,
        "execution_times_ms": [
            4.9,
            5.0,
            5.1,
            5.2,
            5.3,
        ],
    }

    return {
        "analysis": {
            "code_analysis": {
                "summary": "The add function was modified.",
                "changed_components": [
                    {
                        "name": "add",
                        "change_type": "modified",
                    }
                ],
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
                        "The add function returns the sum "
                        "of two values."
                    ),
                    "related_code_component": "add",
                    "reason": "The function behaviour changed.",
                    "code_evidence": (
                        "def add(a, b): return a + b"
                    ),
                    "consequence_if_not_updated": (
                        "Users may misunderstand the function."
                    ),
                }
            ],
            "limitations": [],
        },
        "changed_components": [
            {
                "file_path": "calculator.py",
                "name": "add",
                "change_type": "modified",
            }
        ],
        "impact_analysis": {
            "success": True,
            "impacts": [],
            "affected_files": [],
            "summary": "One component was analysed.",
            "error": None,
        },
        "documentation_impact": {
            "success": True,
            "documentation_impacts": [],
            "unmatched_components": [],
            "summary": "Documentation impact analysis completed.",
        },
        "documentation_impact_graph": {},
        "performance_analysis": {
            "success": True,
            "measurement_type": "repository_analysis_pipeline",
            "previous_version": previous_performance,
            "current_version": current_performance,
            "comparison": {
                "overall_status": "regression",
            },
        },
        "ai_status": "available",
        "ai_error": None,
    }


def test_repository_analysis_saves_both_version_benchmarks(
    performance_api_setup,
    fake_repository_result,
):
    client = performance_api_setup["client"]
    db = performance_api_setup["db"]
    previous_version = performance_api_setup["previous_version"]
    current_version = performance_api_setup["current_version"]

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=fake_repository_result,
    ):
        response = client.post(
            f"/documentation/versions/"
            f"{current_version.id}/analyze-repository"
        )

    assert response.status_code == 201

    data = response.json()

    assert data["analysis_mode"] == "version_comparison"
    assert data["previous_version_id"] == previous_version.id
    assert data["version_id"] == current_version.id
    assert data["ai_status"] == "available"
    assert data["ai_error"] is None

    history = (
        db.query(VersionPerformanceHistory)
        .order_by(
            VersionPerformanceHistory.project_version_id.asc()
        )
        .all()
    )

    assert len(history) == 2

    previous_record = next(
        record
        for record in history
        if record.project_version_id == previous_version.id
    )

    current_record = next(
        record
        for record in history
        if record.project_version_id == current_version.id
    )

    assert previous_record.median_execution_time_ms == 4.3
    assert current_record.median_execution_time_ms == 5.1

    assert previous_record.application_code_executed is False
    assert current_record.application_code_executed is False

    assert (
        db.query(DocumentationReview).count()
        == 1
    )


def test_invalid_benchmark_data_does_not_save_partial_history(
    performance_api_setup,
    fake_repository_result,
):
    client = performance_api_setup["client"]
    db = performance_api_setup["db"]
    current_version = performance_api_setup["current_version"]

    invalid_result = {
        **fake_repository_result,
        "performance_analysis": {
            **fake_repository_result["performance_analysis"],
            "current_version": {
                "measurement_type": (
                    "repository_analysis_pipeline"
                ),
                "repeats": 5,
            },
        },
    }

    with patch(
        "app.api.documentation.analyze_repository_documentation",
        return_value=invalid_result,
    ):
        response = client.post(
            f"/documentation/versions/"
            f"{current_version.id}/analyze-repository"
        )

    assert response.status_code == 500

    assert (
        db.query(VersionPerformanceHistory).count()
        == 0
    )

    assert (
        db.query(DocumentationReview).count()
        == 0
    )
