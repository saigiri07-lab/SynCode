
import subprocess
import sys
import time
from pathlib import Path


def execute_python_file(
    file_path: str,
    timeout: int = 10
) -> dict:

    path = Path(file_path).resolve()

    if not path.exists():
        raise FileNotFoundError("Python file does not exist")

    if not path.is_file():
        raise ValueError("Path must point to a file")

    if path.suffix.lower() != ".py":
        raise ValueError("Only Python files can be executed")

    if timeout <= 0:
        raise ValueError("Timeout must be greater than zero")

    start_time = time.perf_counter()

    try:
        process = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )

        end_time = time.perf_counter()

        return {
            "success": process.returncode == 0,
            "return_code": process.returncode,
            "stdout": process.stdout,
            "stderr": process.stderr,
            "execution_time_seconds": end_time - start_time,
            "timed_out": False,
        }

    except subprocess.TimeoutExpired as error:

        end_time = time.perf_counter()

        return {
            "success": False,
            "return_code": None,
            "stdout": error.stdout or "",
            "stderr": error.stderr or "",
            "execution_time_seconds": end_time - start_time,
            "timed_out": True,
        }
