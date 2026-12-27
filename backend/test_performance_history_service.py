import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.db import Base
from app.models import User, Project, ProjectVersion
from app.services.performance_history_service import (
    save_performance_history,
    get_version_performance_history,
)


@pytest.fixture
def db():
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

    session = TestingSession()

    user = User(
        username="performance_test_user",
        email="performance_test@example.com",
        hashed_password="test_password_hash",
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    project = Project(
        name="Performance Test Project",
        description="Test project",
        source_type="zip",
        owner_id=user.id,
    )

    session.add(project)
    session.commit()
    session.refresh(project)

    version = ProjectVersion(
        project_id=project.id,
        version_number=1,
        upload_id="performance-test-upload",
        source_type="zip",
        storage_path="test_repository",
    )

    session.add(version)
    session.commit()
    session.refresh(version)

    yield session, version

    session.close()
    engine.dispose()


@pytest.fixture
def performance_data():
    return {
        "measurement_type": "repository_analysis_pipeline",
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


def test_save_performance_history(db, performance_data):
    session, version = db

    history = save_performance_history(
        session,
        version.id,
        performance_data,
    )

    assert history.id is not None
    assert history.project_version_id == version.id
    assert history.repeats == 5
    assert history.total_files == 10
    assert history.median_execution_time_ms == 4.3
    assert history.application_code_executed is False


def test_get_performance_history(db, performance_data):
    session, version = db

    save_performance_history(
        session,
        version.id,
        performance_data,
    )

    history = get_version_performance_history(
        session,
        version.id,
    )

    assert len(history) == 1
    assert history[0].project_version_id == version.id


def test_multiple_records_for_same_version(db, performance_data):
    session, version = db

    save_performance_history(
        session,
        version.id,
        performance_data,
    )

    second_data = {
        **performance_data,
        "median_execution_time_ms": 5.0,
    }

    save_performance_history(
        session,
        version.id,
        second_data,
    )

    history = get_version_performance_history(
        session,
        version.id,
    )

    assert len(history) == 2


def test_missing_project_version(db, performance_data):
    session, _ = db

    with pytest.raises(
        ValueError,
        match="Project version does not exist",
    ):
        save_performance_history(
            session,
            99999,
            performance_data,
        )


def test_missing_performance_fields(db):
    session, version = db

    with pytest.raises(
        ValueError,
        match="Missing performance fields",
    ):
        save_performance_history(
            session,
            version.id,
            {},
        )


def test_invalid_execution_times(db, performance_data):
    session, version = db

    invalid_data = {
        **performance_data,
        "execution_times_ms": [],
    }

    with pytest.raises(
        ValueError,
        match="Execution times must be a non-empty list",
    ):
        save_performance_history(
            session,
            version.id,
            invalid_data,
        )


def test_repeat_count_mismatch(db, performance_data):
    session, version = db

    invalid_data = {
        **performance_data,
        "execution_times_ms": [4.1, 4.2],
    }

    with pytest.raises(
        ValueError,
        match="Execution time count must match",
    ):
        save_performance_history(
            session,
            version.id,
            invalid_data,
        )


def test_invalid_version_id(db, performance_data):
    session, _ = db

    with pytest.raises(
        ValueError,
        match="positive integer",
    ):
        save_performance_history(
            session,
            0,
            performance_data,
        )


def test_unavailable_memory_can_be_saved(db, performance_data):
    session, version = db

    unavailable_data = {
        **performance_data,
        "peak_traced_memory_bytes": None,
        "memory_measurement_available": False,
    }

    history = save_performance_history(
        session,
        version.id,
        unavailable_data,
    )

    assert history.peak_traced_memory_bytes is None
    assert history.memory_measurement_available is False