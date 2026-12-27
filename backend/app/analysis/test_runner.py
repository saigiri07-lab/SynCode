
import re
import subprocess
import sys
import time
from pathlib import Path


def run_repository_tests(
    repository_path: str,
    timeout: int = 60
) -> dict:

    root = Path(repository_path).resolve()

    if not root.exists():
        raise FileNotFoundError("Repository directory does not exist")

    if not root.is_dir():
        raise NotADirectoryError("Repository path must be a directory")

    if timeout <= 0:
        raise ValueError("Timeout must be greater than zero")

    command = [
        sys.executable,
        "-m",
        "pytest",
        "-v",
        "--tb=short",
        str(root),
    ]

    start_time = time.perf_counter()

    try:
        process = subprocess.run(
            command,
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )

        end_time = time.perf_counter()

        output = process.stdout + "\n" + process.stderr

        passed = 0
        failed = 0
        skipped = 0
        errors = 0

        summary = re.search(
            r"=+\s*(.*?)\s*in\s+[\d.]+s\s*=+",
            output,
            re.DOTALL,
        )

        if summary:
            summary_text = summary.group(1)

            passed_match = re.search(r"(\d+)\s+passed", summary_text)
            failed_match = re.search(r"(\d+)\s+failed", summary_text)
            skipped_match = re.search(r"(\d+)\s+skipped", summary_text)
            errors_match = re.search(r"(\d+)\s+error", summary_text)

            passed = int(passed_match.group(1)) if passed_match else 0
            failed = int(failed_match.group(1)) if failed_match else 0
            skipped = int(skipped_match.group(1)) if skipped_match else 0
            errors = int(errors_match.group(1)) if errors_match else 0

        total = passed + failed + skipped + errors

        return {
            "success": process.returncode == 0,
            "return_code": process.returncode,
            "total_tests": total,
            "passed": passed,
            "failed": failed,
            "skipped": skipped,
            "errors": errors,
            "execution_time_seconds": end_time - start_time,
            "output": output,
            "timed_out": False,
        }

    except subprocess.TimeoutExpired as error:

        end_time = time.perf_counter()

        return {
            "success": False,
            "return_code": None,
            "total_tests": 0,
            "passed": 0,
            "failed": 0,
            "skipped": 0,
            "errors": 0,
            "execution_time_seconds": end_time - start_time,
            "output": error.stdout or "",
            "timed_out": True,
        }

