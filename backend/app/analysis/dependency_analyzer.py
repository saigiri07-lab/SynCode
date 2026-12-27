
import ast
from pathlib import Path


class DependencyVisitor(ast.NodeVisitor):
    """
    Extract imports, definitions and function/method calls
    from a Python AST.
    """

    def __init__(self, file_path: str):

        self.file_path = file_path

        self.imports = []
        self.definitions = []
        self.calls = []

        self.scope_stack = []

    def current_scope(self) -> str:
        return ".".join(self.scope_stack) or "<module>"

    def visit_Import(self, node: ast.Import):

        for alias in node.names:

            self.imports.append({
                "type": "import",
                "module": alias.name,
                "imported_name": None,
                "alias": alias.asname,
                "level": 0,
                "line_number": node.lineno,
                "file_path": self.file_path,
            })

        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom):

        for alias in node.names:

            self.imports.append({
                "type": "from_import",
                "module": node.module,
                "imported_name": alias.name,
                "alias": alias.asname,
                "level": node.level,
                "line_number": node.lineno,
                "file_path": self.file_path,
            })

        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef):

        qualified_name = ".".join(
            self.scope_stack + [node.name]
        )

        self.definitions.append({
            "name": node.name,
            "qualified_name": qualified_name,
            "kind": "class",
            "parent": self.current_scope(),
            "line_number": node.lineno,
            "end_line_number": getattr(node, "end_lineno", None),
            "file_path": self.file_path,
        })

        self.scope_stack.append(node.name)

        for child in node.body:
            self.visit(child)

        self.scope_stack.pop()

        # Visit decorators, bases and keyword arguments separately.
        for decorator in node.decorator_list:
            self.visit(decorator)

        for base in node.bases:
            self.visit(base)

        for keyword in node.keywords:
            self.visit(keyword.value)

    def visit_FunctionDef(self, node: ast.FunctionDef):

        self._visit_function(node, "function")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):

        self._visit_function(node, "async_function")

    def _visit_function(self, node, kind: str):

        qualified_name = ".".join(
            self.scope_stack + [node.name]
        )

        definition_kind = (
            "method"
            if self.scope_stack
            and any(
                item["kind"] == "class"
                and item["qualified_name"] == ".".join(
                    self.scope_stack[:index + 1]
                )
                for item in self.definitions
                for index in range(len(self.scope_stack))
            )
            else kind
        )

        self.definitions.append({
            "name": node.name,
            "qualified_name": qualified_name,
            "kind": definition_kind,
            "parent": self.current_scope(),
            "line_number": node.lineno,
            "end_line_number": getattr(node, "end_lineno", None),
            "parameters": [
                argument.arg
                for argument in node.args.posonlyargs
                + node.args.args
                + node.args.kwonlyargs
            ],
            "is_async": isinstance(node, ast.AsyncFunctionDef),
            "file_path": self.file_path,
        })

        self.scope_stack.append(node.name)

        # Defaults and decorators execute in the enclosing scope.
        for decorator in node.decorator_list:
            self.visit(decorator)

        for default in node.args.defaults:
            self.visit(default)

        for default in node.args.kw_defaults:
            if default is not None:
                self.visit(default)

        for child in node.body:
            self.visit(child)

        self.scope_stack.pop()

    def visit_Call(self, node: ast.Call):

        caller = self.current_scope()

        callee_name = self._get_call_name(node.func)

        self.calls.append({
            "caller": caller,
            "callee": callee_name,
            "expression": ast.unparse(node.func),
            "line_number": node.lineno,
            "argument_count": len(node.args),
            "keyword_arguments": [
                keyword.arg
                for keyword in node.keywords
            ],
            "file_path": self.file_path,
        })

        self.generic_visit(node)

    @staticmethod
    def _get_call_name(node: ast.AST) -> str:

        if isinstance(node, ast.Name):
            return node.id

        if isinstance(node, ast.Attribute):

            parts = []
            current = node

            while isinstance(current, ast.Attribute):
                parts.append(current.attr)
                current = current.value

            if isinstance(current, ast.Name):
                parts.append(current.id)

            return ".".join(reversed(parts))

        if isinstance(node, ast.Call):
            return DependencyVisitor._get_call_name(node.func)

        return ast.unparse(node)


def analyze_python_dependencies(
    source_code: str,
    file_path: str = "<memory>",
) -> dict:
    """
    Extract static dependencies from Python source code.

    Returns imports, definitions and function/method calls.
    """

    if not isinstance(source_code, str):

        return {
            "success": False,
            "file_path": file_path,
            "imports": [],
            "definitions": [],
            "calls": [],
            "error": "Source code must be a string.",
        }

    try:
        syntax_tree = ast.parse(source_code)

    except SyntaxError as error:

        return {
            "success": False,
            "file_path": file_path,
            "imports": [],
            "definitions": [],
            "calls": [],
            "error": str(error),
        }

    visitor = DependencyVisitor(file_path)
    visitor.visit(syntax_tree)

    return {
        "success": True,
        "file_path": file_path,
        "imports": visitor.imports,
        "definitions": visitor.definitions,
        "calls": visitor.calls,
        "error": None,
        "summary": {
            "total_imports": len(visitor.imports),
            "total_definitions": len(visitor.definitions),
            "total_calls": len(visitor.calls),
        },
    }


def analyze_python_file(file_path: str) -> dict:
    """
    Read a Python file and extract its dependencies.
    """

    path = Path(file_path)

    try:
        source_code = path.read_text(encoding="utf-8")

    except (OSError, UnicodeDecodeError) as error:

        return {
            "success": False,
            "file_path": str(file_path),
            "imports": [],
            "definitions": [],
            "calls": [],
            "error": str(error),
        }

    return analyze_python_dependencies(
        source_code,
        file_path=str(file_path),
    )
