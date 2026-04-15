import ast
from pathlib import Path


APP_DIR = Path(__file__).resolve().parents[1] / "app"
LOGGING_MODULE = APP_DIR / "core" / "logging.py"


def iter_python_files() -> list[Path]:
    return sorted(path for path in APP_DIR.rglob("*.py") if "__pycache__" not in path.parts)


def test_application_code_does_not_use_print() -> None:
    violations: list[str] = []

    for path in iter_python_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "print":
                violations.append(str(path.relative_to(APP_DIR.parent)))

    assert violations == [], f"print() is not allowed in application code: {sorted(set(violations))}"


def test_application_code_uses_shared_logging_module() -> None:
    violations: list[str] = []

    for path in iter_python_files():
        if path == LOGGING_MODULE:
            continue

        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                if any(alias.name == "logging" for alias in node.names):
                    violations.append(str(path.relative_to(APP_DIR.parent)))
            elif isinstance(node, ast.ImportFrom) and node.module == "logging":
                violations.append(str(path.relative_to(APP_DIR.parent)))

    assert violations == [], f"Import logging through app.core.logging only: {sorted(set(violations))}"
