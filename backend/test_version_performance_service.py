import pytest

from app.services import version_performance_service as service


@pytest.fixture
def benchmark_results():
    return [
        {
            "repository_path": "previous",
            "measurement_type": "repository_analysis_pipeline",
            "repeats": 5,
            "warmup_runs": 1,
            "total_files": 10,
            "total_errors": 0,
            "median_execution_time_ms": 100,
            "average_execution_time_ms": 105,
            "peak_traced_memory_bytes": 1000,
            "memory_measurement_available": True,
        },
        {
            "repository_path": "current",
            "measurement_type": "repository_analysis_pipeline",
            "repeats": 5,
            "warmup_runs": 1,
            "total_files": 12,
            "total_errors": 0,
            "median_execution_time_ms": 120,
            "average_execution_time_ms": 125,
            "peak_traced_memory_bytes": 1100,
            "memory_measurement_available": True,
        },
    ]


def test_analyze_version_performance(benchmark_results, monkeypatch):
    calls = []

    def fake_benchmark(**kwargs):
        calls.append(kwargs)
        return benchmark_results[len(calls) - 1]

    def fake_compare(**kwargs):
        return {
            "overall_status": "regression",
            "execution_time": {
                "status": "regression",
                "change_percent": 20.0,
            },
            "peak_traced_memory": {
                "status": "regression",
                "change_percent": 10.0,
            },
        }

    monkeypatch.setattr(
        service,
        "benchmark_repository_analysis",
        fake_benchmark,
    )
    monkeypatch.setattr(
        service,
        "compare_repository_performance",
        fake_compare,
    )

    result = service.analyze_version_performance(
        "previous",
        "current",
    )

    assert result["success"] is True
    assert result["previous_version"] == benchmark_results[0]
    assert result["current_version"] == benchmark_results[1]
    assert result["comparison"]["overall_status"] == "regression"

    assert len(calls) == 2
    assert calls[0]["repository_path"] == "previous"
    assert calls[1]["repository_path"] == "current"


def test_same_benchmark_settings_are_used(monkeypatch):
    calls = []

    def fake_benchmark(**kwargs):
        calls.append(kwargs)
        return {
            "median_execution_time_ms": 10,
            "peak_traced_memory_bytes": 100,
        }

    monkeypatch.setattr(
        service,
        "benchmark_repository_analysis",
        fake_benchmark,
    )
    monkeypatch.setattr(
        service,
        "compare_repository_performance",
        lambda **kwargs: {"overall_status": "stable"},
    )

    service.analyze_version_performance(
        "old",
        "new",
        repeats=7,
        warmup_runs=2,
    )

    assert calls[0]["repeats"] == 7
    assert calls[1]["repeats"] == 7
    assert calls[0]["warmup_runs"] == 2
    assert calls[1]["warmup_runs"] == 2


@pytest.mark.parametrize(
    "previous,current",
    [
        ("", "current"),
        ("previous", ""),
        ("", ""),
    ],
)
def test_repository_paths_are_required(previous, current):
    with pytest.raises(ValueError):
        service.analyze_version_performance(
            previous,
            current,
        )


def test_benchmark_error_is_not_silently_ignored(monkeypatch):
    def fake_benchmark(**kwargs):
        raise FileNotFoundError("Repository not found")

    monkeypatch.setattr(
        service,
        "benchmark_repository_analysis",
        fake_benchmark,
    )

    with pytest.raises(FileNotFoundError):
        service.analyze_version_performance(
            "previous",
            "current",
        )


def test_comparison_error_is_not_silently_ignored(monkeypatch):
    monkeypatch.setattr(
        service,
        "benchmark_repository_analysis",
        lambda **kwargs: {
            "median_execution_time_ms": 10,
            "peak_traced_memory_bytes": 100,
        },
    )

    def fake_compare(**kwargs):
        raise ValueError("Invalid comparison thresholds")

    monkeypatch.setattr(
        service,
        "compare_repository_performance",
        fake_compare,
    )

    with pytest.raises(ValueError):
        service.analyze_version_performance(
            "previous",
            "current",
        )