
import pytest

from app.analysis.dependency_analyzer import (
    analyze_python_dependencies,
    analyze_python_file,
)


def test_extract_imports():

    source = """
import os
import numpy as np
from pricing import calculate_price
from utils import validate as check
"""

    result = analyze_python_dependencies(source)

    assert result["success"] is True
    assert len(result["imports"]) == 4

    assert result["imports"][0]["module"] == "os"
    assert result["imports"][1]["alias"] == "np"

    assert result["imports"][2]["imported_name"] == "calculate_price"

    assert result["imports"][3]["alias"] == "check"


def test_extract_class_and_method():

    source = """
class Checkout:

    def process(self, amount):
        return amount
"""

    result = analyze_python_dependencies(source)

    definitions = result["definitions"]

    assert len(definitions) == 2

    assert definitions[0]["kind"] == "class"
    assert definitions[0]["name"] == "Checkout"

    assert definitions[1]["kind"] == "method"
    assert definitions[1]["qualified_name"] == "Checkout.process"


def test_extract_function_calls():

    source = """
def calculate():
    return validate()

def validate():
    return True
"""

    result = analyze_python_dependencies(source)

    calls = result["calls"]

    assert len(calls) == 1
    assert calls[0]["caller"] == "calculate"
    assert calls[0]["callee"] == "validate"


def test_extract_attribute_calls():

    source = """
def process():
    return service.calculate()
"""

    result = analyze_python_dependencies(source)

    assert len(result["calls"]) == 1

    assert result["calls"][0]["callee"] == "service.calculate"


def test_extract_nested_function():

    source = """
def outer():

    def inner():
        return helper()

    return inner()
"""

    result = analyze_python_dependencies(source)

    definitions = result["definitions"]

    assert any(
        item["qualified_name"] == "outer.inner"
        for item in definitions
    )

    calls = result["calls"]

    assert any(
        item["caller"] == "outer.inner"
        and item["callee"] == "helper"
        for item in calls
    )

    assert any(
        item["caller"] == "outer"
        and item["callee"] == "inner"
        for item in calls
    )


def test_extract_async_function():

    source = """
async def fetch_data():
    return await request()
"""

    result = analyze_python_dependencies(source)

    definition = result["definitions"][0]

    assert definition["kind"] == "async_function"
    assert definition["is_async"] is True


def test_syntax_error():

    source = """
def broken(
    return True
"""

    result = analyze_python_dependencies(source)

    assert result["success"] is False
    assert result["error"] is not None
    assert result["definitions"] == []
    assert result["calls"] == []


def test_empty_source():

    result = analyze_python_dependencies("")

    assert result["success"] is True
    assert result["imports"] == []
    assert result["definitions"] == []
    assert result["calls"] == []


def test_invalid_source_type():

    result = analyze_python_dependencies(None)

    assert result["success"] is False
    assert result["error"] is not None


def test_file_analysis(tmp_path):

    file_path = tmp_path / "sample.py"

    file_path.write_text(
        "def calculate():\n    return validate()\n",
        encoding="utf-8"
    )

    result = analyze_python_file(str(file_path))

    assert result["success"] is True
    assert result["file_path"] == str(file_path)
    assert len(result["definitions"]) == 1
    assert len(result["calls"]) == 1


def test_missing_file(tmp_path):

    file_path = tmp_path / "missing.py"

    result = analyze_python_file(str(file_path))

    assert result["success"] is False
    assert result["error"] is not None


def test_summary_counts():

    source = """
import os

def first():
    return second()

def second():
    return True
"""

    result = analyze_python_dependencies(source)

    assert result["summary"]["total_imports"] == 1
    assert result["summary"]["total_definitions"] == 2
    assert result["summary"]["total_calls"] == 1
