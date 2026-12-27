import pytest

import app.analysis.version_performance as performance


def test_benchmark_repository_analysis(tmp_path, monkeypatch):
    calls = []

    def fake_analyze_repository(path):
        calls.append(path)

        return {
            "repository_path": path,
            "total_files": 3,
            "total_errors": 0,
            "files": [],
            "errors": [],
        }

    monkeypatch.setattr(
        performance,
        "analyze_repository",
        fake_analyze_repository,
    )

    result = performance.benchmark_repository_analysis(
        str(tmp_path),
        repeats=3,
        warmup_runs=2,
    )

    assert len(calls) == 6
    assert result["repeats"] == 3
    assert result["warmup_runs"] == 2
    assert result["total_files"] == 3
    assert result["total_errors"] == 0
    assert len(result["execution_times_ms"]) == 3
    assert result["average_execution_time_ms"] >= 0
    assert result["median_execution_time_ms"] >= 0
    assert result["minimum_execution_time_ms"] >= 0
    assert result["maximum_execution_time_ms"] >= 0
    assert result["application_code_executed"] is False


def test_benchmark_empty_repository(tmp_path, monkeypatch):
    monkeypatch.setattr(
        performance,
        "analyze_repository",
        lambda path: {
            "total_files": 0,
            "total_errors": 0,
        },
    )

    result = performance.benchmark_repository_analysis(
        str(tmp_path),
        repeats=2,
        warmup_runs=0,
    )

    assert result["total_files"] == 0
    assert len(result["execution_times_ms"]) == 2


def test_benchmark_missing_repository():
    with pytest.raises(FileNotFoundError):
        performance.benchmark_repository_analysis(
            "missing_repository_path"
        )


def test_benchmark_path_must_be_directory(tmp_path):
    file_path = tmp_path / "file.py"
    file_path.write_text("pass", encoding="utf-8")

    with pytest.raises(ValueError, match="directory"):
        performance.benchmark_repository_analysis(
            str(file_path)
        )


@pytest.mark.parametrize("repeats", [0, -1, 1.5, True, "5"])
def test_benchmark_rejects_invalid_repeats(tmp_path, repeats):
    with pytest.raises(ValueError, match="repeats"):
        performance.benchmark_repository_analysis(
            str(tmp_path),
            repeats=repeats,
        )


@pytest.mark.parametrize("warmup_runs", [-1, 1.5, True, "2"])
def test_benchmark_rejects_invalid_warmups(
    tmp_path,
    warmup_runs,
):
    with pytest.raises(ValueError, match="warmup_runs"):
        performance.benchmark_repository_analysis(
            str(tmp_path),
            warmup_runs=warmup_runs,
        )


def test_benchmark_propagates_analysis_error(tmp_path, monkeypatch):
    def fail_analysis(path):
        raise RuntimeError("Analysis failed")

    monkeypatch.setattr(
        performance,
        "analyze_repository",
        fail_analysis,
    )

    with pytest.raises(RuntimeError, match="Analysis failed"):
        performance.benchmark_repository_analysis(
            str(tmp_path),
            warmup_runs=0,
        )


def test_compare_detects_execution_time_regression():
    previous = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": 1000,
    }

    current = {
        "median_execution_time_ms": 120,
        "peak_traced_memory_bytes": 1000,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "regression"
    assert result["execution_time"]["status"] == "regression"
    assert result["execution_time"]["change_percent"] == 20
    assert result["peak_traced_memory"]["status"] == "stable"


def test_compare_detects_memory_regression():
    previous = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": 1000,
    }

    current = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": 1300,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "regression"
    assert result["peak_traced_memory"]["status"] == "regression"


def test_compare_detects_improvement():
    previous = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": 1000,
    }

    current = {
        "median_execution_time_ms": 80,
        "peak_traced_memory_bytes": 800,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "improvement"
    assert result["execution_time"]["status"] == "improvement"
    assert result["peak_traced_memory"]["status"] == "improvement"


def test_compare_detects_stable_performance():
    previous = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": 1000,
    }

    current = {
        "median_execution_time_ms": 105,
        "peak_traced_memory_bytes": 1050,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "stable"


def test_compare_zero_baseline_is_inconclusive():
    previous = {
        "median_execution_time_ms": 0,
        "peak_traced_memory_bytes": 0,
    }

    current = {
        "median_execution_time_ms": 10,
        "peak_traced_memory_bytes": 100,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["overall_status"] == "inconclusive"
    assert result["execution_time"]["status"] == "inconclusive"
    assert result["peak_traced_memory"]["status"] == "inconclusive"


def test_compare_missing_memory_is_inconclusive():
    previous = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": None,
    }

    current = {
        "median_execution_time_ms": 100,
        "peak_traced_memory_bytes": None,
    }

    result = performance.compare_repository_performance(
        previous,
        current,
    )

    assert result["execution_time"]["status"] == "stable"
    assert result["peak_traced_memory"]["status"] == "inconclusive"
    assert result["overall_status"] == "inconclusive"


@pytest.mark.parametrize(
    "threshold",
    [-1, True, "10"],
)
def test_compare_rejects_invalid_thresholds(threshold):
    with pytest.raises(ValueError):
        performance.compare_repository_performance(
            {},
            {},
            regression_threshold_percent=threshold,
        )


def test_compare_reports_measurement_limitations():
    result = performance.compare_repository_performance(
        {
            "median_execution_time_ms": 100,
            "peak_traced_memory_bytes": 1000,
        },
        {
            "median_execution_time_ms": 100,
            "peak_traced_memory_bytes": 1000,
        },
    )

    assert result["measurement_type"] == (
        "repository_analysis_pipeline"
    )
    assert len(result["limitations"]) >= 4