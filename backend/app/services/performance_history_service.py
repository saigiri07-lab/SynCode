
import math

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.project_version import ProjectVersion
from app.models.version_performance_history import (
    VersionPerformanceHistory,
)


class PerformanceHistoryError(Exception):
    """Raised when performance history operations fail."""


def _validate_project_version_id(project_version_id: int) -> None:
    if (
        isinstance(project_version_id, bool)
        or not isinstance(project_version_id, int)
        or project_version_id <= 0
    ):
        raise ValueError(
            "project_version_id must be a positive integer."
        )


def _is_valid_non_negative_number(value) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value >= 0
    )


def _build_performance_history(
    db: Session,
    project_version_id: int,
    performance_data: dict,
) -> VersionPerformanceHistory:
    _validate_project_version_id(project_version_id)

    if not isinstance(performance_data, dict):
        raise ValueError(
            "Performance data must be a dictionary."
        )

    required_fields = (
        "measurement_type",
        "repeats",
        "warmup_runs",
        "total_files",
        "total_errors",
        "execution_times_ms",
        "average_execution_time_ms",
        "median_execution_time_ms",
        "minimum_execution_time_ms",
        "maximum_execution_time_ms",
        "peak_traced_memory_bytes",
        "memory_measurement_available",
    )

    missing_fields = [
        field
        for field in required_fields
        if field not in performance_data
    ]

    if missing_fields:
        raise ValueError(
            "Missing performance fields: "
            + ", ".join(missing_fields)
        )

    project_version = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.id == project_version_id)
        .first()
    )

    if project_version is None:
        raise ValueError(
            "Project version does not exist."
        )

    execution_times = performance_data["execution_times_ms"]
    repeats = performance_data["repeats"]

    if (
        isinstance(repeats, bool)
        or not isinstance(repeats, int)
        or repeats <= 0
    ):
        raise ValueError(
            "repeats must be a positive integer."
        )

    if (
        not isinstance(execution_times, list)
        or not execution_times
    ):
        raise ValueError(
            "Execution times must be a non-empty list."
        )

    if len(execution_times) != repeats:
        raise ValueError(
            "Execution time count must match the repeat count."
        )

    if any(
        not _is_valid_non_negative_number(value)
        for value in execution_times
    ):
        raise ValueError(
            "Execution times must contain finite non-negative numbers."
        )

    for field in (
        "warmup_runs",
        "total_files",
        "total_errors",
    ):
        value = performance_data[field]

        if (
            isinstance(value, bool)
            or not isinstance(value, int)
            or value < 0
        ):
            raise ValueError(
                f"{field} must be a non-negative integer."
            )

    for field in (
        "average_execution_time_ms",
        "median_execution_time_ms",
        "minimum_execution_time_ms",
        "maximum_execution_time_ms",
    ):
        value = performance_data[field]

        if not _is_valid_non_negative_number(value):
            raise ValueError(
                f"{field} must be a finite non-negative number."
            )

    peak_memory = performance_data["peak_traced_memory_bytes"]

    if (
        peak_memory is not None
        and (
            isinstance(peak_memory, bool)
            or not isinstance(peak_memory, int)
            or peak_memory < 0
        )
    ):
        raise ValueError(
            "Peak traced memory must be a non-negative integer or None."
        )

    measurement_type = performance_data["measurement_type"]

    if (
        not isinstance(measurement_type, str)
        or not measurement_type.strip()
    ):
        raise ValueError(
            "measurement_type must be a non-empty string."
        )

    memory_available = performance_data[
        "memory_measurement_available"
    ]

    if not isinstance(memory_available, bool):
        raise ValueError(
            "memory_measurement_available must be a boolean."
        )

    if memory_available and peak_memory is None:
        raise ValueError(
            "Peak memory is required when memory measurement is available."
        )

    return VersionPerformanceHistory(
        project_version_id=project_version_id,
        measurement_type=measurement_type,
        repeats=repeats,
        warmup_runs=performance_data["warmup_runs"],
        total_files=performance_data["total_files"],
        total_errors=performance_data["total_errors"],
        execution_times_ms=execution_times,
        average_execution_time_ms=(
            performance_data["average_execution_time_ms"]
        ),
        median_execution_time_ms=(
            performance_data["median_execution_time_ms"]
        ),
        minimum_execution_time_ms=(
            performance_data["minimum_execution_time_ms"]
        ),
        maximum_execution_time_ms=(
            performance_data["maximum_execution_time_ms"]
        ),
        peak_traced_memory_bytes=peak_memory,
        memory_measurement_available=memory_available,
        application_code_executed=False,
    )


def save_performance_history_batch(
    db: Session,
    records: list[dict],
    commit: bool = True,
) -> list[VersionPerformanceHistory]:
    """
    Validate and stage multiple version benchmarks.

    With commit=True, all records are committed together.

    With commit=False, records are flushed but left in the
    current transaction for the caller to commit.

    Every item must contain project_version_id and performance_data.
    """

    if not isinstance(records, list) or not records:
        raise ValueError(
            "Performance history records must be a non-empty list."
        )

    if not isinstance(commit, bool):
        raise ValueError(
            "commit must be a boolean."
        )

    histories = []

    try:
        # Build and validate every record before adding any history.
        for record in records:
            if not isinstance(record, dict):
                raise ValueError(
                    "Each performance history record must be a dictionary."
                )

            if (
                "project_version_id" not in record
                or "performance_data" not in record
            ):
                raise ValueError(
                    "Each record requires project_version_id "
                    "and performance_data."
                )

            history = _build_performance_history(
                db=db,
                project_version_id=record["project_version_id"],
                performance_data=record["performance_data"],
            )

            histories.append(history)

        db.add_all(histories)
        db.flush()

        if commit:
            db.commit()

            for history in histories:
                db.refresh(history)

        return histories

    except SQLAlchemyError as error:
        db.rollback()
        raise PerformanceHistoryError(
            "Could not save performance history."
        ) from error

    except Exception:
        db.rollback()
        raise


def save_performance_history(
    db: Session,
    project_version_id: int,
    performance_data: dict,
    commit: bool = True,
) -> VersionPerformanceHistory:
    """
    Persist one repository-analysis benchmark for a project version.

    Set commit=False to leave it in the caller's transaction.
    """

    histories = save_performance_history_batch(
        db=db,
        records=[
            {
                "project_version_id": project_version_id,
                "performance_data": performance_data,
            }
        ],
        commit=commit,
    )

    return histories[0]


def get_version_performance_history(
    db: Session,
    project_version_id: int,
) -> list[VersionPerformanceHistory]:
    """Return all benchmark records for a project version."""

    _validate_project_version_id(project_version_id)

    project_version = (
        db.query(ProjectVersion)
        .filter(ProjectVersion.id == project_version_id)
        .first()
    )

    if project_version is None:
        raise ValueError(
            "Project version does not exist."
        )

    return (
        db.query(VersionPerformanceHistory)
        .filter(
            VersionPerformanceHistory.project_version_id
            == project_version_id
        )
        .order_by(
            VersionPerformanceHistory.created_at.desc(),
            VersionPerformanceHistory.id.desc(),
        )
        .all()
    )
