import tracemalloc

import pytest

from app.analysis.performance_analyzer import (
    benchmark_execution,
    benchmark_input_sizes,
    measure_execution,
    measure_memory,
)


def add_numbers(a, b):
    return a + b


def return_text():
    return "SynCode"


def test_measure_execution_result():
    result = measure_execution(add_numbers, 10, 20)

    assert result["result"] == 30


def test_execution_time_is_non_negative():
    result = measure_execution(add_numbers, 5, 5)

    assert result["execution_time_seconds"] >= 0


def test_execution_time_in_milliseconds():
    result = measure_execution(add_numbers, 5, 5)

    assert result["execution_time_ms"] >= 0


def test_measure_execution_with_no_arguments():
    result = measure_execution(return_text)

    assert result["result"] == "SynCode"


def test_execution_time_fields_exist():
    result = measure_execution(add_numbers, 2, 3)

    assert "execution_time_seconds" in result
    assert "execution_time_ms" in result


def test_benchmark_execution_returns_result_and_statistics():
    result = benchmark_execution(
        add_numbers,
        10,
        20,
        repeats=5,
        warmup_runs=2,
    )

    assert result["result"] == 30
    assert result["repeats"] == 5
    assert result["warmup_runs"] == 2
    assert len(result["execution_times_ms"]) == 5

    assert result["average_execution_time_ms"] >= 0
    assert result["median_execution_time_ms"] >= 0
    assert result["minimum_execution_time_ms"] >= 0
    assert result["maximum_execution_time_ms"] >= 0

    assert (
        result["minimum_execution_time_ms"]
        <= result["median_execution_time_ms"]
        <= result["maximum_execution_time_ms"]
    )


def test_benchmark_execution_without_warmup():
    result = benchmark_execution(
        return_text,
        repeats=3,
        warmup_runs=0,
    )

    assert result["result"] == "SynCode"
    assert len(result["execution_times_ms"]) == 3


def test_benchmark_execution_rejects_invalid_repeats():
    with pytest.raises(ValueError):
        benchmark_execution(
            add_numbers,
            1,
            2,
            repeats=0,
        )


def test_benchmark_execution_rejects_negative_warmup():
    with pytest.raises(ValueError):
        benchmark_execution(
            add_numbers,
            1,
            2,
            warmup_runs=-1,
        )


def test_benchmark_execution_rejects_non_callable():
    with pytest.raises(TypeError):
        benchmark_execution(
            "not a function",
            repeats=2,
        )


def test_measure_memory_returns_result_and_metrics():
    def allocate_data():
        data = [0] * 10000
        return len(data)

    result = measure_memory(allocate_data)

    assert result["result"] == 10000
    assert result["current_memory_bytes"] >= 0
    assert result["peak_memory_bytes"] >= 0
    assert (
        result["peak_memory_bytes"]
        >= result["current_memory_bytes"]
    )


def test_measure_memory_stops_tracemalloc_when_started_internally():
    if tracemalloc.is_tracing():
        pytest.skip("Another test has already started tracemalloc")

    measure_memory(return_text)

    assert tracemalloc.is_tracing() is False


def test_measure_memory_preserves_existing_tracemalloc_session():
    was_tracing = tracemalloc.is_tracing()

    if not was_tracing:
        tracemalloc.start()

    try:
        result = measure_memory(return_text)

        assert result["result"] == "SynCode"
        assert tracemalloc.is_tracing() is True

    finally:
        if not was_tracing and tracemalloc.is_tracing():
            tracemalloc.stop()


def test_measure_memory_rejects_non_callable():
    with pytest.raises(TypeError):
        measure_memory("not a function")


def test_benchmark_input_sizes():
    def calculate_sum(values):
        return sum(values)

    result = benchmark_input_sizes(
        calculate_sum,
        input_sizes=[10, 100, 1000],
        argument_factory=lambda size: (list(range(size)),),
        repeats=3,
        warmup_runs=1,
    )

    assert result["function_name"] == "calculate_sum"
    assert result["repeats"] == 3
    assert len(result["measurements"]) == 3

    assert [
        item["input_size"]
        for item in result["measurements"]
    ] == [10, 100, 1000]

    for item in result["measurements"]:
        assert len(item["execution_times_ms"]) == 3
        assert item["average_execution_time_ms"] >= 0


def test_benchmark_input_sizes_rejects_empty_sizes():
    with pytest.raises(ValueError):
        benchmark_input_sizes(
            add_numbers,
            input_sizes=[],
            argument_factory=lambda size: (size, size),
        )


def test_benchmark_input_sizes_rejects_negative_size():
    with pytest.raises(ValueError):
        benchmark_input_sizes(
            add_numbers,
            input_sizes=[-1],
            argument_factory=lambda size: (size, size),
        )


def test_benchmark_input_sizes_requires_tuple_arguments():
    with pytest.raises(TypeError):
        benchmark_input_sizes(
            add_numbers,
            input_sizes=[5],
            argument_factory=lambda size: [size, size],
        )


def test_benchmark_input_sizes_rejects_non_callable_factory():
    with pytest.raises(TypeError):
        benchmark_input_sizes(
            add_numbers,
            input_sizes=[5],
            argument_factory=None,
        )