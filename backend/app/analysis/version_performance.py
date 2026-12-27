
from pathlib import Path
import math
import statistics
import time
import tracemalloc

from app.analysis.repository_analyzer import analyze_repository


def benchmark_repository_analysis(
    repository_path: str,
    repeats: int = 5,
    warmup_runs: int = 1,
) -> dict:
    """
    Benchmark SynCode's repository-analysis pipeline.

    This analyses repository files as data. It does not execute
    Python programs contained in the repository.

    Timing measurements are collected without tracemalloc overhead.
    Peak traced memory is measured in a separate analysis run.
    """

    root = Path(repository_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Repository path does not exist.")

    if not root.is_dir():
        raise ValueError("Repository path must be a directory.")

    if (
        isinstance(repeats, bool)
        or not isinstance(repeats, int)
        or repeats <= 0
    ):
        raise ValueError("repeats must be a positive integer.")

    if (
        isinstance(warmup_runs, bool)
        or not isinstance(warmup_runs, int)
        or warmup_runs < 0
    ):
        raise ValueError("warmup_runs must be a non-negative integer.")

    for _ in range(warmup_runs):
        analyze_repository(str(root))

    execution_times_ms = []
    latest_result = None

    for _ in range(repeats):
        start = time.perf_counter()

        latest_result = analyze_repository(str(root))

        elapsed = time.perf_counter() - start

        execution_times_ms.append(elapsed * 1000)

    if not isinstance(latest_result, dict):
        raise ValueError(
            "Repository analyzer must return a dictionary."
        )

    average_time = statistics.mean(execution_times_ms)
    median_time = statistics.median(execution_times_ms)

    peak_memory_bytes = None
    memory_measurement_available = False

    # Do not interfere with a tracemalloc session owned by another
    # part of the application.
    if not tracemalloc.is_tracing():
        tracemalloc.start()

        try:
            tracemalloc.reset_peak()
            analyze_repository(str(root))

            _, peak_memory_bytes = tracemalloc.get_traced_memory()
            memory_measurement_available = True

        finally:
            tracemalloc.stop()

    return {
        "repository_path": str(root),
        "measurement_type": "repository_analysis_pipeline",
        "application_code_executed": False,
        "repeats": repeats,
        "warmup_runs": warmup_runs,
        "total_files": latest_result.get("total_files", 0),
        "total_errors": latest_result.get("total_errors", 0),
        "execution_times_ms": execution_times_ms,
        "average_execution_time_ms": average_time,
        "median_execution_time_ms": median_time,
        "minimum_execution_time_ms": min(execution_times_ms),
        "maximum_execution_time_ms": max(execution_times_ms),
        "peak_traced_memory_bytes": peak_memory_bytes,
        "memory_measurement_available": memory_measurement_available,
    }


def _is_valid_metric(value) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
        and value >= 0
    )


def _classify_metric_change(
    previous_value: float | int | None,
    current_value: float | int | None,
    regression_threshold_percent: float,
    improvement_threshold_percent: float,
) -> dict:

    if (
        not _is_valid_metric(previous_value)
        or not _is_valid_metric(current_value)
        or previous_value <= 0
    ):
        return {
            "status": "inconclusive",
            "previous_value": previous_value,
            "current_value": current_value,
            "change_percent": None,
        }

    change_percent = (
        (current_value - previous_value)
        / previous_value
    ) * 100

    if not math.isfinite(change_percent):
        return {
            "status": "inconclusive",
            "previous_value": previous_value,
            "current_value": current_value,
            "change_percent": None,
        }

    if change_percent >= regression_threshold_percent:
        status = "regression"
    elif change_percent <= -improvement_threshold_percent:
        status = "improvement"
    else:
        status = "stable"

    return {
        "status": status,
        "previous_value": previous_value,
        "current_value": current_value,
        "change_percent": change_percent,
    }


def compare_repository_performance(
    previous_performance: dict,
    current_performance: dict,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
) -> dict:
    """
    Compare two repository-analysis benchmark reports.

    Higher execution time and memory usage are treated as worse.
    Thresholds prevent small changes from being labelled as
    meaningful regressions or improvements.
    """

    if not isinstance(previous_performance, dict):
        raise ValueError("previous_performance must be a dictionary.")

    if not isinstance(current_performance, dict):
        raise ValueError("current_performance must be a dictionary.")

    for name, value in (
        ("regression_threshold_percent", regression_threshold_percent),
        ("improvement_threshold_percent", improvement_threshold_percent),
    ):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
        ):
            raise ValueError(
                f"{name} must be a finite non-negative number."
            )

    time_comparison = _classify_metric_change(
        previous_performance.get("median_execution_time_ms"),
        current_performance.get("median_execution_time_ms"),
        regression_threshold_percent,
        improvement_threshold_percent,
    )

    previous_memory = previous_performance.get(
        "peak_traced_memory_bytes"
    )
    current_memory = current_performance.get(
        "peak_traced_memory_bytes"
    )

    # Explicitly unavailable memory measurements must not be compared.
    # Missing flags remain compatible with older benchmark reports.
    if (
        previous_performance.get("memory_measurement_available") is False
        or current_performance.get("memory_measurement_available") is False
    ):
        previous_memory = None
        current_memory = None

    memory_comparison = _classify_metric_change(
        previous_memory,
        current_memory,
        regression_threshold_percent,
        improvement_threshold_percent,
    )

    statuses = {
        time_comparison["status"],
        memory_comparison["status"],
    }

    if "regression" in statuses:
        overall_status = "regression"
    elif statuses == {"improvement"}:
        overall_status = "improvement"
    elif statuses == {"stable"}:
        overall_status = "stable"
    else:
        overall_status = "inconclusive"

    return {
        "measurement_type": "repository_analysis_pipeline",
        "overall_status": overall_status,
        "thresholds": {
            "regression_percent": regression_threshold_percent,
            "improvement_percent": improvement_threshold_percent,
        },
        "execution_time": time_comparison,
        "peak_traced_memory": memory_comparison,
        "limitations": [
            "Measures SynCode repository-analysis performance, not the runtime of the analysed application.",
            "Does not execute code from the analysed repository.",
            "Observed timings can be affected by operating-system scheduling and filesystem caching.",
            "Peak traced memory covers Python allocations tracked by tracemalloc, not total process memory.",
            "Observed measurements do not establish formal algorithmic time complexity.",
        ],
    }
