
import ast

from app.analysis.code_extractor import extract_code_structure


def test_extract_function():

    source = """
def calculate_price(price, tax):
    return price + tax
"""

    tree = ast.parse(source)
    result = extract_code_structure(tree)

    assert len(result["functions"]) == 1
    assert result["functions"][0]["name"] == "calculate_price"
    assert result["functions"][0]["parameters"] == ["price", "tax"]


def test_extract_class_and_method():

    source = """
class Calculator:
    def add(self, a, b):
        return a + b
"""

    tree = ast.parse(source)
    result = extract_code_structure(tree)

    assert len(result["classes"]) == 1
    assert result["classes"][0]["name"] == "Calculator"

    methods = result["classes"][0]["methods"]

    assert len(methods) == 1
    assert methods[0]["name"] == "add"


def test_extract_docstring():

    source = '''
def greet(name):
    """Greets a user."""
    return f"Hello {name}"
'''

    tree = ast.parse(source)
    result = extract_code_structure(tree)

    assert result["functions"][0]["docstring"] == "Greets a user."


def test_extract_return_annotation():

    source = """
def calculate(price: float) -> float:
    return price
"""

    tree = ast.parse(source)
    result = extract_code_structure(tree)

    assert result["functions"][0]["return_type"] == "float"


def test_empty_file():

    tree = ast.parse("")
    result = extract_code_structure(tree)

    assert result["functions"] == []
    assert result["classes"] == []
