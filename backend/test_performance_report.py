
from app.analysis.performance_report import generate_performance_report


def test_function_performance():
    metrics = [
        {"execution_time_ms": 10},
        {"execution_time_ms": 20},
        {"execution_time_ms": 30},
    ]

    report = generate_performance_report(
        function_metrics=metrics
    )

    assert report["function_performance"]["total_functions_measured"] == 3
    assert report["function_performance"]["average_execution_time_ms"] == 20


def test_code_execution_metrics():
    execution = {
        "success": True,
        "execution_time_seconds": 1.5,
        "timed_out": False,
    }

    report = generate_performance_report(
        execution_result=execution
    )

    assert report["code_execution"]["success"] is True
    assert report["code_execution"]["execution_time_seconds"] == 1.5


def test_test_performance_metrics():
    test_result = {
        "success": False,
        "total_tests": 5,
        "passed": 3,
        "failed": 2,
        "skipped": 0,
        "execution_time_seconds": 2.5,
    }

    report = generate_performance_report(
        test_result=test_result
    )

    assert report["test_performance"]["total_tests"] == 5
    assert report["test_performance"]["passed"] == 3
    assert report["test_performance"]["failed"] == 2


def test_combined_performance_report():
    metrics = [
        {"execution_time_ms": 5},
        {"execution_time_ms": 15},
    ]

    execution = {
        "success": True,
        "execution_time_seconds": 0.5,
        "timed_out": False,
    }

    tests = {
        "success": True,
        "total_tests": 4,
        "passed": 4,
        "failed": 0,
        "skipped": 0,
        "execution_time_seconds": 1.2,
    }

    report = generate_performance_report(
        function_metrics=metrics,
        execution_result=execution,
        test_result=tests,
    )

    assert report["summary"]["total_functions_measured"] == 2
    assert report["summary"]["average_function_time_ms"] == 10
    assert report["summary"]["code_execution_success"] is True
    assert report["summary"]["tests_passed"] == 4
    assert report["summary"]["tests_failed"] == 0


def test_empty_performance_report():
    report = generate_performance_report()

    assert report["function_performance"]["total_functions_measured"] == 0
    assert report["function_performance"]["average_execution_time_ms"] == 0
    assert report["test_performance"]["total_tests"] == 0


def test_timeout_is_reported():
    execution = {
        "success": False,
        "execution_time_seconds": 10,
        "timed_out": True,
    }

    report = generate_performance_report(
        execution_result=execution
    )

    assert report["code_execution"]["timed_out"] is True
