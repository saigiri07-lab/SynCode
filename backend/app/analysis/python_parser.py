
import ast


def parse_python_file(file_path: str) -> dict:

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            source_code = file.read()

    except (OSError, UnicodeDecodeError) as error:
        return {
            "success": False,
            "file_path": file_path,
            "error": str(error),
            "tree": None,
        }

    try:
        syntax_tree = ast.parse(source_code)

    except SyntaxError as error:
        return {
            "success": False,
            "file_path": file_path,
            "error": str(error),
            "tree": None,
        }

    return {
        "success": True,
        "file_path": file_path,
        "error": None,
        "tree": syntax_tree,
    }
