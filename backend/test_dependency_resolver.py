
from app.analysis.dependency_resolver import (
    resolve_repository_dependencies,
)


def create_file(root, relative_path, content):
    file_path = root / relative_path
    file_path.parent.mkdir(parents=True, exist_ok=True)

    file_path.write_text(content, encoding="utf-8")

    return file_path


def test_resolve_direct_function_import(tmp_path):
    create_file(
        tmp_path,
        "pricing.py",
        """
def calculate_price(amount):
    return amount * 2
"""
    )

    create_file(
        tmp_path,
        "main.py",
        """
from pricing import calculate_price

def process():
    return calculate_price(100)
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    assert result["success"] is True

    dependencies = result["import_dependencies"]

    assert len(dependencies) == 1
    assert dependencies[0]["resolution_status"] == "resolved"
    assert dependencies[0]["target_module"] == "pricing"

    calls = result["call_dependencies"]

    assert len(calls) == 1
    assert calls[0]["resolution_status"] == "resolved"
    assert calls[0]["target_module"] == "pricing"
    assert calls[0]["target_component"] == "calculate_price"


def test_resolve_aliased_function_import(tmp_path):
    create_file(
        tmp_path,
        "pricing.py",
        """
def calculate_price(amount):
    return amount
"""
    )

    create_file(
        tmp_path,
        "main.py",
        """
from pricing import calculate_price as calculate

def process():
    return calculate(100)
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    calls = result["call_dependencies"]

    assert len(calls) == 1
    assert calls[0]["resolution_status"] == "resolved"
    assert calls[0]["target_component"] == "calculate_price"


def test_resolve_module_import(tmp_path):
    create_file(
        tmp_path,
        "pricing.py",
        """
def calculate_price(amount):
    return amount
"""
    )

    create_file(
        tmp_path,
        "main.py",
        """
import pricing

def process():
    return pricing.calculate_price(100)
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    calls = result["call_dependencies"]

    assert len(calls) == 1
    assert calls[0]["resolution_status"] == "resolved"
    assert calls[0]["target_module"] == "pricing"
    assert calls[0]["target_component"] == "calculate_price"


def test_unresolved_external_import(tmp_path):
    create_file(
        tmp_path,
        "main.py",
        """
from external_package import some_function

def process():
    return some_function()
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    assert len(result["import_dependencies"]) == 1

    assert (
        result["import_dependencies"][0]["resolution_status"]
        == "unresolved"
    )

    assert len(result["call_dependencies"]) == 1

    assert (
        result["call_dependencies"][0]["resolution_status"]
        == "unresolved"
    )

    assert result["call_dependencies"][0]["target_file"] is None


def test_resolve_relative_import(tmp_path):
    create_file(
        tmp_path,
        "package/__init__.py",
        ""
    )

    create_file(
        tmp_path,
        "package/pricing.py",
        """
def calculate_price(amount):
    return amount
"""
    )

    create_file(
        tmp_path,
        "package/main.py",
        """
from .pricing import calculate_price

def process():
    return calculate_price(100)
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    assert any(
        item["target_module"] == "package.pricing"
        and item["resolution_status"] == "resolved"
        for item in result["import_dependencies"]
    )

    assert any(
        item["target_module"] == "package.pricing"
        and item["resolution_status"] == "resolved"
        for item in result["call_dependencies"]
    )


def test_local_function_call(tmp_path):
    create_file(
        tmp_path,
        "main.py",
        """
def helper():
    return True

def process():
    return helper()
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    calls = result["call_dependencies"]

    assert len(calls) == 1
    assert calls[0]["resolution_status"] == "resolved"
    assert calls[0]["target_file"] is not None
    assert calls[0]["target_component"] == "helper"


def test_missing_repository():
    result = resolve_repository_dependencies(
        "this_repository_does_not_exist"
    )

    assert result["success"] is False
    assert result["error"] is not None


def test_repository_path_is_file(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text("print('hello')", encoding="utf-8")

    result = resolve_repository_dependencies(str(file_path))

    assert result["success"] is False


def test_empty_repository(tmp_path):
    result = resolve_repository_dependencies(str(tmp_path))

    assert result["success"] is True
    assert result["modules"] == {}
    assert result["files"] == {}
    assert result["import_dependencies"] == []
    assert result["call_dependencies"] == []


def test_dependency_summary(tmp_path):
    create_file(
        tmp_path,
        "pricing.py",
        """
def calculate():
    return True
"""
    )

    create_file(
        tmp_path,
        "main.py",
        """
from pricing import calculate

def process():
    return calculate()
"""
    )

    result = resolve_repository_dependencies(str(tmp_path))

    summary = result["summary"]

    assert summary["total_python_files"] == 2
    assert summary["total_import_dependencies"] == 1
    assert summary["resolved_import_dependencies"] == 1
    assert summary["total_call_dependencies"] == 1
    assert summary["resolved_call_dependencies"] == 1
