import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models.user import User
from app.models.project import Project
from app.models.project_version import ProjectVersion
from app.models.version_performance_history import (
    VersionPerformanceHistory,
)
from app.services.performance_regression_tracker import (
    track_project_performance_regressions,
    _classify_regression_severity,
)


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def project_with_versions(db):
    user = User(
        username="regression_user",
        email="regression@example.com",
        hashed_password="test-password",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="Regression Test Project",
        description="Regression tracking test",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    versions = []

    for number in range(1, 5):
        version = ProjectVersion(
            project_id=project.id,
            version_number=number,
            upload_id=f"regression-upload-{number}",
            source_type="zip",
            storage_path=f"storage/regression-{number}",
        )

        db.add(version)
        db.commit()
        db.refresh(version)
        versions.append(version)

    return project, versions


def add_record(
    db,
    version_id,
    median,
    memory,
):
    record = VersionPerformanceHistory(
        project_version_id=version_id,
        measurement_type="repository_analysis_pipeline",
        repeats=3,
        warmup_runs=1,
        total_files=10,
        total_errors=0,
        execution_times_ms=[
            median - 10,
            median,
            median + 10,
        ],
        average_execution_time_ms=median,
        median_execution_time_ms=median,
        minimum_execution_time_ms=median - 10,
        maximum_execution_time_ms=median + 10,
        peak_traced_memory_bytes=memory,
        memory_measurement_available=memory is not None,
        application_code_executed=False,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return record


def test_classifies_low_severity():
    assert _classify_regression_severity(
        12.0,
        10.0,
        20.0,
        30.0,
    ) == "low"


def test_classifies_medium_severity():
    assert _classify_regression_severity(
        22.0,
        10.0,
        20.0,
        30.0,
    ) == "medium"


def test_classifies_high_severity():
    assert _classify_regression_severity(
        35.0,
        10.0,
        20.0,
        30.0,
    ) == "high"


def test_classifies_below_threshold():
    assert _classify_regression_severity(
        5.0,
        10.0,
        20.0,
        30.0,
    ) == "below_threshold"


def test_classifies_inconclusive():
    assert _classify_regression_severity(
        None,
        10.0,
        20.0,
        30.0,
    ) == "inconclusive"


def test_detects_high_execution_time_regression(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, 1000)
    add_record(db, versions[1].id, 140.0, 1000)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_regressions"] == 1
    assert result["overall_status"] == "high_regression_detected"
    assert result["affected_versions"] == [2]

    regression = result["regressions"][0]

    assert regression["current_version_number"] == 2
    assert regression["severity"] == "high"
    assert regression["regressed_metrics"][0]["metric"] == "execution_time"


def test_detects_memory_regression(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, 1000)
    add_record(db, versions[1].id, 100.0, 1250)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_regressions"] == 1

    metrics = result["regressions"][0]["regressed_metrics"]

    assert len(metrics) == 1
    assert metrics[0]["metric"] == "peak_traced_memory"
    assert metrics[0]["change_percent"] == pytest.approx(25.0)
    assert metrics[0]["severity"] == "medium"


def test_detects_both_metric_regressions(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, 1000)
    add_record(db, versions[1].id, 125.0, 1300)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    metrics = result["regressions"][0]["regressed_metrics"]

    assert len(metrics) == 2
    assert {
        metric["metric"]
        for metric in metrics
    } == {
        "execution_time",
        "peak_traced_memory",
    }


def test_does_not_report_improvements_as_regressions(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 150.0, 1500)
    add_record(db, versions[1].id, 100.0, 1000)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_regressions"] == 0
    assert result["overall_status"] == "no_regression_detected"
    assert result["regressions"] == []


def test_detects_multiple_regressions_across_versions(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, 1000)
    add_record(db, versions[1].id, 115.0, 1000)
    add_record(db, versions[2].id, 150.0, 1000)
    add_record(db, versions[3].id, 150.0, 1000)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_comparisons"] == 3
    assert result["total_regressions"] == 2
    assert result["affected_versions"] == [2, 3]
    assert result["severity_counts"]["low"] == 1
    assert result["severity_counts"]["high"] == 1


def test_handles_insufficient_history(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, 1000)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_comparisons"] == 0
    assert result["total_regressions"] == 0
    assert result["overall_status"] == "insufficient_history"


def test_handles_unavailable_memory(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_record(db, versions[0].id, 100.0, None)
    add_record(db, versions[1].id, 120.0, None)

    result = track_project_performance_regressions(
        db,
        project.id,
    )

    assert result["total_regressions"] == 1

    metrics = result["regressions"][0]["regressed_metrics"]

    assert len(metrics) == 1
    assert metrics[0]["metric"] == "execution_time"


def test_rejects_invalid_severity_thresholds(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    with pytest.raises(ValueError):
        track_project_performance_regressions(
            db,
            project.id,
            medium_threshold_percent=35.0,
            high_threshold_percent=30.0,
        )


def test_rejects_medium_threshold_below_regression_threshold(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    with pytest.raises(ValueError):
        track_project_performance_regressions(
            db,
            project.id,
            regression_threshold_percent=20.0,
            medium_threshold_percent=15.0,
        )


def test_rejects_invalid_project_id(db):
    with pytest.raises(ValueError):
        track_project_performance_regressions(
            db,
            0,
        )