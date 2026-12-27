
import ast


def extract_code_structure(syntax_tree: ast.Module) -> dict:

    functions = []
    classes = []

    for node in syntax_tree.body:

        # Extract top-level functions
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

            functions.append({
                "name": node.name,
                "parameters": [
                    argument.arg
                    for argument in node.args.args
                ],
                "return_type": (
                    ast.unparse(node.returns)
                    if node.returns else None
                ),
                "line_number": node.lineno,
                "docstring": ast.get_docstring(node),
            })

        # Extract top-level classes
        elif isinstance(node, ast.ClassDef):

            methods = []

            for class_node in node.body:

                if isinstance(
                    class_node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    methods.append({
                        "name": class_node.name,
                        "parameters": [
                            argument.arg
                            for argument in class_node.args.args
                        ],
                        "return_type": (
                            ast.unparse(class_node.returns)
                            if class_node.returns else None
                        ),
                        "line_number": class_node.lineno,
                        "docstring": ast.get_docstring(class_node),
                    })

            classes.append({
                "name": node.name,
                "line_number": node.lineno,
                "docstring": ast.get_docstring(node),
                "methods": methods,
            })

    return {
        "functions": functions,
        "classes": classes,
    }
