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
from app.services.performance_history_comparison import (
    compare_version_performance,
    get_project_performance_history,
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
        username="history_user",
        email="history@example.com",
        hashed_password="test-password",
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    project = Project(
        name="History Test Project",
        description="Performance history test",
        source_type="zip",
        owner_id=user.id,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    versions = []

    for number in range(1, 4):
        version = ProjectVersion(
            project_id=project.id,
            version_number=number,
            upload_id=f"history-upload-{number}",
            source_type="zip",
            storage_path=f"storage/version-{number}",
        )

        db.add(version)
        db.commit()
        db.refresh(version)
        versions.append(version)

    return project, versions


def add_performance_record(
    db,
    version_id,
    median=100.0,
    average=105.0,
    minimum=90.0,
    maximum=120.0,
    memory=1000,
    repeats=3,
):
    record = VersionPerformanceHistory(
        project_version_id=version_id,
        measurement_type="repository_analysis_pipeline",
        repeats=repeats,
        warmup_runs=1,
        total_files=10,
        total_errors=0,
        execution_times_ms=[
            median - 10,
            median,
            median + 10,
        ][:repeats],
        average_execution_time_ms=average,
        median_execution_time_ms=median,
        minimum_execution_time_ms=minimum,
        maximum_execution_time_ms=maximum,
        peak_traced_memory_bytes=memory,
        memory_measurement_available=memory is not None,
        application_code_executed=False,
    )

    db.add(record)
    db.commit()
    db.refresh(record)

    return record


def test_compare_version_performance_detects_regression():
    previous = VersionPerformanceHistory(
        project_version_id=1,
        median_execution_time_ms=100.0,
        peak_traced_memory_bytes=1000,
    )

    current = VersionPerformanceHistory(
        project_version_id=2,
        median_execution_time_ms=120.0,
        peak_traced_memory_bytes=1200,
    )

    result = compare_version_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "regression"
    assert result["execution_time"]["status"] == "regression"
    assert result["peak_traced_memory"]["status"] == "regression"
    assert result["execution_time"]["change_percent"] == pytest.approx(20.0)


def test_compare_version_performance_detects_improvement():
    previous = VersionPerformanceHistory(
        project_version_id=1,
        median_execution_time_ms=100.0,
        peak_traced_memory_bytes=1000,
    )

    current = VersionPerformanceHistory(
        project_version_id=2,
        median_execution_time_ms=80.0,
        peak_traced_memory_bytes=800,
    )

    result = compare_version_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "improvement"
    assert result["execution_time"]["status"] == "improvement"
    assert result["peak_traced_memory"]["status"] == "improvement"


def test_compare_version_performance_detects_stable_result():
    previous = VersionPerformanceHistory(
        project_version_id=1,
        median_execution_time_ms=100.0,
        peak_traced_memory_bytes=1000,
    )

    current = VersionPerformanceHistory(
        project_version_id=2,
        median_execution_time_ms=105.0,
        peak_traced_memory_bytes=1050,
    )

    result = compare_version_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "stable"


def test_compare_version_performance_handles_unavailable_memory():
    previous = VersionPerformanceHistory(
        project_version_id=1,
        median_execution_time_ms=100.0,
        peak_traced_memory_bytes=None,
    )

    current = VersionPerformanceHistory(
        project_version_id=2,
        median_execution_time_ms=100.0,
        peak_traced_memory_bytes=None,
    )

    result = compare_version_performance(
        previous,
        current,
    )

    assert result["execution_time"]["status"] == "stable"
    assert result["peak_traced_memory"]["status"] == "inconclusive"
    assert result["overall_status"] == "inconclusive"


def test_get_project_history_with_no_benchmarks(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    result = get_project_performance_history(
        db,
        project.id,
    )

    assert result["success"] is True
    assert result["total_versions"] == 3
    assert result["benchmarked_versions"] == 0
    assert result["versions_without_benchmarks"] == 3
    assert result["total_comparisons"] == 0
    assert result["comparisons"] == []

    assert all(
        version["benchmark_available"] is False
        for version in result["timeline"]
    )


def test_get_project_history_with_one_benchmarked_version(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_performance_record(
        db,
        versions[0].id,
    )

    result = get_project_performance_history(
        db,
        project.id,
    )

    assert result["benchmarked_versions"] == 1
    assert result["versions_without_benchmarks"] == 2
    assert result["total_comparisons"] == 0
    assert result["timeline"][0]["benchmark_available"] is True
    assert result["timeline"][1]["benchmark_available"] is False


def test_get_project_history_compares_versions(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_performance_record(
        db,
        versions[0].id,
        median=100.0,
        memory=1000,
    )

    add_performance_record(
        db,
        versions[1].id,
        median=125.0,
        memory=1250,
    )

    result = get_project_performance_history(
        db,
        project.id,
    )

    assert result["benchmarked_versions"] == 2
    assert result["total_comparisons"] == 1

    comparison = result["comparisons"][0]

    assert comparison["previous_version_number"] == 1
    assert comparison["current_version_number"] == 2
    assert comparison["overall_status"] == "regression"


def test_get_project_history_preserves_version_order(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    # Insert benchmark records in reverse version order.
    add_performance_record(db, versions[2].id)
    add_performance_record(db, versions[0].id)
    add_performance_record(db, versions[1].id)

    result = get_project_performance_history(
        db,
        project.id,
    )

    version_numbers = [
        item["version_number"]
        for item in result["timeline"]
    ]

    assert version_numbers == [1, 2, 3]


def test_get_project_history_uses_latest_record_per_version(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_performance_record(
        db,
        versions[0].id,
        median=100.0,
        memory=1000,
    )

    latest_record = add_performance_record(
        db,
        versions[0].id,
        median=150.0,
        memory=1500,
    )

    result = get_project_performance_history(
        db,
        project.id,
    )

    performance = result["timeline"][0]["performance"]

    assert performance["history_id"] == latest_record.id
    assert performance["median_execution_time_ms"] == 150.0
    assert result["benchmarked_versions"] == 1
    assert result["total_comparisons"] == 0


def test_get_project_history_skips_unbenchmarked_versions_in_comparison(
    db,
    project_with_versions,
):
    project, versions = project_with_versions

    add_performance_record(
        db,
        versions[0].id,
        median=100.0,
        memory=1000,
    )

    # Version 2 deliberately has no benchmark.
    add_performance_record(
        db,
        versions[2].id,
        median=120.0,
        memory=1200,
    )

    result = get_project_performance_history(
        db,
        project.id,
    )

    assert result["total_versions"] == 3
    assert result["benchmarked_versions"] == 2
    assert result["versions_without_benchmarks"] == 1
    assert result["total_comparisons"] == 1

    comparison = result["comparisons"][0]

    assert comparison["previous_version_number"] == 1
    assert comparison["current_version_number"] == 3


def test_get_project_history_rejects_invalid_project_id(db):
    with pytest.raises(ValueError, match="positive integer"):
        get_project_performance_history(
            db,
            0,
        )


def test_get_project_history_rejects_missing_project(db):
    with pytest.raises(ValueError, match="No project versions found"):
        get_project_performance_history(
            db,
            999,
        )


@pytest.mark.parametrize(
    "threshold",
    [-1, float("nan"), float("inf"), True],
)
def test_get_project_history_rejects_invalid_threshold(
    db,
    project_with_versions,
    threshold,
):
    project, versions = project_with_versions

    with pytest.raises(ValueError):
        get_project_performance_history(
            db,
            project.id,
            regression_threshold_percent=threshold,
        )