from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models import ProjectVersion, VersionPerformanceHistory


def create_test_database():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSession = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    return engine, TestingSession()


def test_performance_history_model_creation():
    engine, db = create_test_database()

    try:
        history = VersionPerformanceHistory(
            project_version_id=1,
            measurement_type="repository_analysis_pipeline",
            repeats=5,
            warmup_runs=1,
            total_files=10,
            total_errors=0,
            execution_times_ms=[
                4.1,
                4.2,
                4.3,
                4.4,
                4.5,
            ],
            average_execution_time_ms=4.3,
            median_execution_time_ms=4.3,
            minimum_execution_time_ms=4.1,
            maximum_execution_time_ms=4.5,
            peak_traced_memory_bytes=150000,
            memory_measurement_available=True,
            application_code_executed=False,
        )

        assert history.project_version_id == 1
        assert history.repeats == 5
        assert history.total_files == 10
        assert history.median_execution_time_ms == 4.3
        assert history.peak_traced_memory_bytes == 150000
        assert history.application_code_executed is False

    finally:
        db.close()
        engine.dispose()


def test_performance_history_allows_unavailable_memory():
    history = VersionPerformanceHistory(
        project_version_id=1,
        measurement_type="repository_analysis_pipeline",
        repeats=5,
        warmup_runs=1,
        total_files=3,
        total_errors=0,
        execution_times_ms=[4.1, 4.2, 4.3, 4.4, 4.5],
        average_execution_time_ms=4.3,
        median_execution_time_ms=4.3,
        minimum_execution_time_ms=4.1,
        maximum_execution_time_ms=4.5,
        peak_traced_memory_bytes=None,
        memory_measurement_available=False,
        application_code_executed=False,
    )

    assert history.peak_traced_memory_bytes is None
    assert history.memory_measurement_available is False


def test_performance_history_table_exists():
    assert "version_performance_history" in Base.metadata.tables


def test_performance_history_has_version_foreign_key():
    table = Base.metadata.tables["version_performance_history"]

    foreign_keys = list(table.foreign_keys)

    assert len(foreign_keys) == 1
    assert foreign_keys[0].target_fullname == "project_versions.id"


def test_performance_history_supports_multiple_records_per_version():
    table = Base.metadata.tables["version_performance_history"]

    project_version_column = table.columns["project_version_id"]

    assert project_version_column.unique is not True