import pytest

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
def performance_api_setup():
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    user1 = User(
        username="performanceuser1",
        email="performanceuser1@test.com",
        hashed_password="test",
        is_active=True,
    )

    user2 = User(
        username="performanceuser2",
        email="performanceuser2@test.com",
        hashed_password="test",
        is_active=True,
    )

    db.add_all([user1, user2])
    db.commit()

    db.refresh(user1)
    db.refresh(user2)

    project = Project(
        name="Performance Test Project",
        source_type="zip",
        owner_id=user1.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    version1 = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="performance-upload-1",
        source_type="zip",
        storage_path="test/version1",
    )

    version2 = ProjectVersion(
        project_id=project.id,
        version_number=2,
        upload_id="performance-upload-2",
        source_type="zip",
        storage_path="test/version2",
    )

    db.add_all([version1, version2])
    db.commit()

    db.refresh(version1)
    db.refresh(version2)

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
        "project": project,
        "version1": version1,
        "version2": version2,
        "current_user": current_user,
    }

    client.close()
    app.dependency_overrides.clear()

    db.close()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def add_performance_record(
    db,
    project_version_id,
    median_time,
    peak_memory,
):
    record = VersionPerformanceHistory(
        project_version_id=project_version_id,
        measurement_type="repository_analysis_pipeline",
        repeats=3,
        warmup_runs=1,
        total_files=10,
        total_errors=0,
        execution_times_ms=[
            median_time - 1,
            median_time,
            median_time + 1,
        ],
        average_execution_time_ms=median_time,
        median_execution_time_ms=median_time,
        minimum_execution_time_ms=median_time - 1,
        maximum_execution_time_ms=median_time + 1,
        peak_traced_memory_bytes=peak_memory,
        memory_measurement_available=True,
        application_code_executed=False,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return record


def test_get_performance_history(performance_api_setup):
    setup = performance_api_setup

    add_performance_record(
        setup["db"],
        setup["version1"].id,
        100.0,
        100000,
    )

    add_performance_record(
        setup["db"],
        setup["version2"].id,
        105.0,
        105000,
    )

    response = setup["client"].get(
        f"/performance/projects/{setup['project'].id}/history"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["total_versions"] == 2
    assert data["benchmarked_versions"] == 2
    assert data["total_comparisons"] == 1

    assert len(data["timeline"]) == 2
    assert len(data["comparisons"]) == 1

    assert (
        data["comparisons"][0]["overall_status"]
        == "stable"
    )


def test_get_performance_regressions(performance_api_setup):
    setup = performance_api_setup

    add_performance_record(
        setup["db"],
        setup["version1"].id,
        100.0,
        100000,
    )

    add_performance_record(
        setup["db"],
        setup["version2"].id,
        150.0,
        150000,
    )

    response = setup["client"].get(
        f"/performance/projects/{setup['project'].id}/regressions"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["success"] is True
    assert data["overall_status"] == "high_regression_detected"
    assert data["total_regressions"] == 1
    assert data["severity_counts"]["high"] == 1

    assert len(data["regressions"]) == 1

    metrics = data["regressions"][0]["regressed_metrics"]

    assert len(metrics) == 2


def test_history_rejects_another_users_project(
    performance_api_setup,
):
    setup = performance_api_setup

    setup["current_user"]["user"] = setup["user2"]

    response = setup["client"].get(
        f"/performance/projects/{setup['project'].id}/history"
    )

    assert response.status_code == 404


def test_regressions_reject_another_users_project(
    performance_api_setup,
):
    setup = performance_api_setup

    setup["current_user"]["user"] = setup["user2"]

    response = setup["client"].get(
        f"/performance/projects/{setup['project'].id}/regressions"
    )

    assert response.status_code == 404


def test_history_rejects_missing_project(
    performance_api_setup,
):
    response = performance_api_setup["client"].get(
        "/performance/projects/99999/history"
    )

    assert response.status_code == 404


def test_regressions_reject_invalid_severity_thresholds(
    performance_api_setup,
):
    project_id = performance_api_setup["project"].id

    response = performance_api_setup["client"].get(
        f"/performance/projects/{project_id}/regressions",
        params={
            "medium_threshold_percent": 40,
            "high_threshold_percent": 30,
        },
    )

    assert response.status_code == 422


def test_history_rejects_invalid_comparison_threshold(
    performance_api_setup,
):
    project_id = performance_api_setup["project"].id

    response = performance_api_setup["client"].get(
        f"/performance/projects/{project_id}/history",
        params={
            "regression_threshold_percent": -5,
        },
    )

    assert response.status_code == 422