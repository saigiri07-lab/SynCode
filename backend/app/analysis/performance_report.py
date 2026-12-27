
def generate_performance_report(
    function_metrics: list | None = None,
    execution_result: dict | None = None,
    test_result: dict | None = None,
) -> dict:

    function_metrics = function_metrics or {}

    execution_result = execution_result or {}
    test_result = test_result or {}

    function_times = [
        metric["execution_time_ms"]
        for metric in function_metrics
        if "execution_time_ms" in metric
    ]

    average_function_time = (
        sum(function_times) / len(function_times)
        if function_times else 0
    )

    return {
        "function_performance": {
            "total_functions_measured": len(function_times),
            "average_execution_time_ms": average_function_time,
            "execution_times_ms": function_times,
        },

        "code_execution": {
            "success": execution_result.get("success"),
            "execution_time_seconds": execution_result.get(
                "execution_time_seconds"
            ),
            "timed_out": execution_result.get("timed_out", False),
        },

        "test_performance": {
            "success": test_result.get("success"),
            "total_tests": test_result.get("total_tests", 0),
            "passed": test_result.get("passed", 0),
            "failed": test_result.get("failed", 0),
            "skipped": test_result.get("skipped", 0),
            "execution_time_seconds": test_result.get(
                "execution_time_seconds"
            ),
        },

        "summary": {
            "total_functions_measured": len(function_times),
            "average_function_time_ms": average_function_time,
            "code_execution_success": execution_result.get("success"),
            "tests_passed": test_result.get("passed", 0),
            "tests_failed": test_result.get("failed", 0),
        },
    }
