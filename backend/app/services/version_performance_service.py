from app.analysis.version_performance import (
    benchmark_repository_analysis,
    compare_repository_performance,
)


def analyze_version_performance(
    previous_repository_path: str,
    current_repository_path: str,
    repeats: int = 5,
    warmup_runs: int = 1,
    regression_threshold_percent: float = 10.0,
    improvement_threshold_percent: float = 10.0,
) -> dict:
    """
    Benchmark two repository versions and compare their
    repository-analysis performance.

    Both versions are analysed using the same benchmark settings.
    The comparison uses median execution time and peak traced memory.
    """

    if not previous_repository_path:
        raise ValueError(
            "Previous repository path is required."
        )

    if not current_repository_path:
        raise ValueError(
            "Current repository path is required."
        )

    previous_performance = benchmark_repository_analysis(
        repository_path=previous_repository_path,
        repeats=repeats,
        warmup_runs=warmup_runs,
    )

    current_performance = benchmark_repository_analysis(
        repository_path=current_repository_path,
        repeats=repeats,
        warmup_runs=warmup_runs,
    )

    comparison = compare_repository_performance(
        previous_performance=previous_performance,
        current_performance=current_performance,
        regression_threshold_percent=regression_threshold_percent,
        improvement_threshold_percent=improvement_threshold_percent,
    )

    return {
        "success": True,
        "measurement_type": "repository_analysis_pipeline",
        "previous_version": previous_performance,
        "current_version": current_performance,
        "comparison": comparison,
    }