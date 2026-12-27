
from app.analysis.performance_analyzer import measure_execution
from app.analysis.code_executor import execute_python_file
from app.analysis.test_runner import run_repository_tests
from app.analysis.performance_report import generate_performance_report
from app.analysis.security_scanner import scan_repository_security
from app.analysis.security_report import generate_security_report


def add_numbers(a, b):
    return a + b


def test_function_measurement_to_performance_report():
    measurement = measure_execution(add_numbers, 10, 20)

    report = generate_performance_report(
        function_metrics=[measurement]
    )

    assert report["summary"]["total_functions_measured"] == 1
    assert report["summary"]["average_function_time_ms"] >= 0


def test_code_execution_to_performance_report(tmp_path):
    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "print('SynCode')",
        encoding="utf-8"
    )

    execution = execute_python_file(str(file_path))

    report = generate_performance_report(
        execution_result=execution
    )

    assert report["code_execution"]["success"] is True


def test_test_runner_to_performance_report(tmp_path):
    test_file = tmp_path / "test_sample.py"

    test_file.write_text(
        "def test_addition():\n"
        "    assert 2 + 2 == 4\n",
        encoding="utf-8"
    )

    test_result = run_repository_tests(str(tmp_path))

    report = generate_performance_report(
        test_result=test_result
    )

    assert report["test_performance"]["total_tests"] == 1
    assert report["test_performance"]["passed"] == 1


def test_security_scan_to_security_report(tmp_path):
    file_path = tmp_path / "unsafe.py"

    file_path.write_text(
        "eval('1 + 1')\n",
        encoding="utf-8"
    )

    scan_result = scan_repository_security(str(tmp_path))

    report = generate_security_report(scan_result)

    assert report["success"] is True
    assert report["summary"]["total_issues"] >= 1


def test_security_report_groups_issues(tmp_path):
    file_path = tmp_path / "unsafe.py"

    file_path.write_text(
        "eval('1 + 1')\n",
        encoding="utf-8"
    )

    scan_result = scan_repository_security(str(tmp_path))

    report = generate_security_report(scan_result)

    total_grouped = sum(
        len(issues)
        for issues in report["issues_by_severity"].values()
    )

    assert total_grouped == report["summary"]["high"] + report["summary"]["medium"] + report["summary"]["low"]


def test_empty_repository_reports(tmp_path):
    scan_result = scan_repository_security(str(tmp_path))

    security_report = generate_security_report(scan_result)

    performance_report = generate_performance_report()

    assert security_report["summary"]["total_issues"] == 0
    assert performance_report["summary"]["total_functions_measured"] == 0
