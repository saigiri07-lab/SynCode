import statistics
import time
import tracemalloc
from collections.abc import Callable, Iterable
from typing import Any


def measure_execution(
    function: Callable,
    *args,
    **kwargs
) -> dict:
    """Measure one function invocation."""
    start_time = time.perf_counter()

    result = function(*args, **kwargs)

    end_time = time.perf_counter()
    execution_time = end_time - start_time

    return {
        "result": result,
        "execution_time_seconds": execution_time,
        "execution_time_ms": execution_time * 1000,
    }


def benchmark_execution(
    function: Callable,
    *args,
    repeats: int = 10,
    warmup_runs: int = 1,
    **kwargs
) -> dict:
    """
    Benchmark a function over repeated invocations.

    Warm-up runs are excluded from the reported measurements.
    The result from the final measured invocation is returned.
    """
    if not callable(function):
        raise TypeError("function must be callable")

    if not isinstance(repeats, int) or isinstance(repeats, bool):
        raise TypeError("repeats must be an integer")

    if not isinstance(warmup_runs, int) or isinstance(warmup_runs, bool):
        raise TypeError("warmup_runs must be an integer")

    if repeats <= 0:
        raise ValueError("repeats must be greater than zero")

    if warmup_runs < 0:
        raise ValueError("warmup_runs cannot be negative")

    for _ in range(warmup_runs):
        function(*args, **kwargs)

    measurements = []
    final_result = None

    for _ in range(repeats):
        measurement = measure_execution(
            function,
            *args,
            **kwargs,
        )

        final_result = measurement["result"]
        measurements.append(
            measurement["execution_time_ms"]
        )

    average_time = statistics.mean(measurements)
    median_time = statistics.median(measurements)

    return {
        "result": final_result,
        "repeats": repeats,
        "warmup_runs": warmup_runs,
        "execution_times_ms": measurements,
        "average_execution_time_ms": average_time,
        "median_execution_time_ms": median_time,
        "minimum_execution_time_ms": min(measurements),
        "maximum_execution_time_ms": max(measurements),
        "total_execution_time_ms": sum(measurements),
    }


def measure_memory(
    function: Callable,
    *args,
    **kwargs
) -> dict:
    """
    Measure traced Python memory while a function executes.

    This measures Python allocations tracked by tracemalloc.
    It does not represent total process or operating-system memory.
    """
    if not callable(function):
        raise TypeError("function must be callable")

    already_tracing = tracemalloc.is_tracing()

    if already_tracing:
        baseline_current, _ = tracemalloc.get_traced_memory()
        tracemalloc.reset_peak()
    else:
        tracemalloc.start()
        baseline_current = 0

    try:
        result = function(*args, **kwargs)

        current_bytes, peak_bytes = tracemalloc.get_traced_memory()

        return {
            "result": result,
            "current_memory_bytes": max(
                0,
                current_bytes - baseline_current,
            ),
            "peak_memory_bytes": max(
                0,
                peak_bytes - baseline_current,
            ),
        }

    finally:
        if not already_tracing and tracemalloc.is_tracing():
            tracemalloc.stop()


def benchmark_input_sizes(
    function: Callable,
    input_sizes: Iterable[int],
    argument_factory: Callable[[int], tuple],
    repeats: int = 5,
    warmup_runs: int = 1,
) -> dict:
    """
    Benchmark a function at different input sizes.

    argument_factory(size) must return a tuple of positional
    arguments to pass to function.
    """
    if not callable(function):
        raise TypeError("function must be callable")

    if not callable(argument_factory):
        raise TypeError("argument_factory must be callable")

    if repeats <= 0:
        raise ValueError("repeats must be greater than zero")

    if warmup_runs < 0:
        raise ValueError("warmup_runs cannot be negative")

    sizes = list(input_sizes)

    if not sizes:
        raise ValueError("input_sizes cannot be empty")

    if any(
        not isinstance(size, int) or isinstance(size, bool) or size < 0
        for size in sizes
    ):
        raise ValueError(
            "Every input size must be a non-negative integer"
        )

    results = []

    for size in sizes:
        arguments = argument_factory(size)

        if not isinstance(arguments, tuple):
            raise TypeError(
                "argument_factory must return a tuple"
            )

        benchmark = benchmark_execution(
            function,
            *arguments,
            repeats=repeats,
            warmup_runs=warmup_runs,
        )

        results.append({
            "input_size": size,
            "average_execution_time_ms": (
                benchmark["average_execution_time_ms"]
            ),
            "median_execution_time_ms": (
                benchmark["median_execution_time_ms"]
            ),
            "minimum_execution_time_ms": (
                benchmark["minimum_execution_time_ms"]
            ),
            "maximum_execution_time_ms": (
                benchmark["maximum_execution_time_ms"]
            ),
            "execution_times_ms": benchmark["execution_times_ms"],
        })

    return {
        "function_name": getattr(
            function,
            "__name__",
            function.__class__.__name__,
        ),
        "repeats": repeats,
        "warmup_runs": warmup_runs,
        "measurements": results,
    }