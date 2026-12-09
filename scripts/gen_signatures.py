"""Generate a markdown index of signatures declared under src/.

The document lists module-level classes and functions, public methods with
their arguments, declaration lines, call-site counts and heuristic dead-code
candidates. It is written to docs/context/signatures.md.

Conventions:
- "declaration line" is the line of the def/class keyword;
- a public method has no single leading underscore, so __init__ is included;
- calls are counted by name, so obj.save(...) and save(...) both add to save.
"""

import ast
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOT = REPO_ROOT / "src"
TESTS_ROOT = REPO_ROOT / "tests"
OUTPUT_PATH = REPO_ROOT / "docs" / "context" / "signatures.md"

NOTE = "Файл сгенерирован `scripts/gen_signatures.py`, руками не править."
DEAD_CODE_SKIPS = {"__init__", "main", "health"}
MAX_DEFAULT_LENGTH = 30

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
DeclarationNode = ast.ClassDef | FunctionNode


class Totals:
    """Counters for the console report."""

    def __init__(self) -> None:
        self.files = 0
        self.classes = 0
        self.functions = 0
        self.methods = 0
        self.candidates = 0


def _relative(path: Path) -> str:
    """Return a repository-relative POSIX path."""
    return path.relative_to(REPO_ROOT).as_posix()


def _iter_sources() -> list[Path]:
    """Return every Python file under src/ in a stable order."""
    return sorted(SOURCE_ROOT.rglob("*.py"), key=_relative)


def _parse(path: Path) -> ast.Module:
    """Parse a Python file into an AST."""
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def _count_calls() -> Counter[str]:
    """Count calls by callee name across src/ and tests/."""
    counts: Counter[str] = Counter()
    for root in (SOURCE_ROOT, TESTS_ROOT):
        for path in root.rglob("*.py"):
            for node in ast.walk(_parse(path)):
                if not isinstance(node, ast.Call):
                    continue
                if isinstance(node.func, ast.Name):
                    counts[node.func.id] += 1
                elif isinstance(node.func, ast.Attribute):
                    counts[node.func.attr] += 1
    return counts


def _shorten(text: str) -> str:
    """Trim a rendered default value to keep the table narrow."""
    if len(text) <= MAX_DEFAULT_LENGTH:
        return text
    return text[: MAX_DEFAULT_LENGTH - 3].rstrip() + "..."


def _format_parameter(argument: ast.arg, default: ast.expr | None) -> str:
    """Render one parameter with its annotation and default."""
    text = argument.arg
    if argument.annotation is not None:
        text += f": {ast.unparse(argument.annotation)}"
    if default is not None:
        text += f" = {_shorten(ast.unparse(default))}"
    return text


def _format_arguments(node: FunctionNode) -> str:
    """Render a compact argument list for a function or method."""
    arguments = node.args
    positional = [*arguments.posonlyargs, *arguments.args]
    padding = [None] * (len(positional) - len(arguments.defaults))
    defaults: list[ast.expr | None] = [*padding, *arguments.defaults]

    parts: list[str] = []
    for index, (argument, default) in enumerate(zip(positional, defaults, strict=True)):
        parts.append(_format_parameter(argument, default))
        if arguments.posonlyargs and index + 1 == len(arguments.posonlyargs):
            parts.append("/")

    if arguments.vararg is not None:
        parts.append(f"*{_format_parameter(arguments.vararg, None)}")
    elif arguments.kwonlyargs:
        parts.append("*")

    for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True):
        parts.append(_format_parameter(argument, default))

    if arguments.kwarg is not None:
        parts.append(f"**{_format_parameter(arguments.kwarg, None)}")

    return "(" + ", ".join(parts) + ")"


def _is_public(name: str) -> bool:
    """Return True for public names and dunder names such as __init__."""
    if not name.startswith("_"):
        return True
    return name.startswith("__") and name.endswith("__")


def _declarations(tree: ast.Module) -> list[DeclarationNode]:
    """Return module-level classes and functions in source order."""
    return [node for node in tree.body if isinstance(node, ast.ClassDef | FunctionNode)]


def _public_methods(class_node: ast.ClassDef) -> list[FunctionNode]:
    """Return public methods of a class in source order."""
    return [
        node for node in class_node.body if isinstance(node, FunctionNode) and _is_public(node.name)
    ]


def _count_declarations(declarations: list[DeclarationNode]) -> tuple[int, int]:
    """Return the number of classes and functions among declarations."""
    classes = sum(isinstance(node, ast.ClassDef) for node in declarations)
    return classes, len(declarations) - classes


def _code(text: str) -> str:
    """Wrap text in a markdown code span."""
    return f"`{text}`"


def _cell(text: str) -> str:
    """Escape a value for a markdown table cell."""
    return text.replace("|", "\\|").replace("\n", " ")


def _row(cells: list[str]) -> str:
    """Render one markdown table row."""
    return "| " + " | ".join(cells) + " |"


def _bases_cell(node: ast.ClassDef) -> str:
    """Render the base classes cell of a class row."""
    if not node.bases:
        return "—"
    bases = "(" + ", ".join(ast.unparse(base) for base in node.bases) + ")"
    return _cell(_code(bases))


def _class_row(node: ast.ClassDef, call_counts: Counter[str]) -> str:
    """Render a class declaration row."""
    return _row(
        [
            _cell(_code(f"class {node.name}")),
            _bases_cell(node),
            str(node.lineno),
            str(call_counts[node.name]),
        ]
    )


def _callable_row(name: str, node: FunctionNode, call_counts: Counter[str]) -> str:
    """Render a function or method row."""
    return _row(
        [
            _cell(_code(name)),
            _cell(_code(_format_arguments(node))),
            str(node.lineno),
            str(call_counts[node.name]),
        ]
    )


def _is_dead_candidate(name: str, call_counts: Counter[str]) -> bool:
    """Return True for a never-called function or method worth a look."""
    if call_counts[name] != 0:
        return False
    return name not in DEAD_CODE_SKIPS and not name.startswith("test_")


def _build_markdown(call_counts: Counter[str], totals: Totals) -> str:
    """Build the complete markdown document."""
    sources = _iter_sources()
    trees = {path: _parse(path) for path in sources}
    totals.files = len(sources)

    summary = [_row(["Путь", "Классы", "Функции"]), _row(["---", "---", "---"])]
    for path in sources:
        classes, functions = _count_declarations(_declarations(trees[path]))
        totals.classes += classes
        totals.functions += functions
        summary.append(_row([_cell(_code(_relative(path))), str(classes), str(functions)]))

    sections: list[str] = []
    candidates: list[tuple[str, str, int]] = []
    for path in sources:
        relative = _relative(path)
        rows = [_row(["Объект", "Аргументы", "Строка", "Вызовов"]), _row(["---"] * 4)]
        has_declarations = False
        for declaration in _declarations(trees[path]):
            has_declarations = True
            if isinstance(declaration, ast.ClassDef):
                rows.append(_class_row(declaration, call_counts))
                for method in _public_methods(declaration):
                    display_name = f"{declaration.name}.{method.name}"
                    rows.append(_callable_row(display_name, method, call_counts))
                    totals.methods += 1
                    if _is_dead_candidate(method.name, call_counts):
                        candidates.append((display_name, relative, method.lineno))
            else:
                rows.append(_callable_row(declaration.name, declaration, call_counts))
                if _is_dead_candidate(declaration.name, call_counts):
                    candidates.append((declaration.name, relative, declaration.lineno))
        if has_declarations:
            sections.extend(["", f"## {_code(relative)}", "", *rows])

    totals.candidates = len(candidates)
    dead_lines = ["", "## Кандидаты в мёртвый код", ""]
    if candidates:
        dead_lines.append(
            "Функции и методы без вызовов в `src/` и `tests/`, кроме `__init__`, `main`, "
            "`health` и `test_*`. Декораторы и передача по ссылке не учитываются."
        )
        dead_lines.append("")
        dead_lines.append(_row(["Объект", "Файл", "Строка"]))
        dead_lines.append(_row(["---", "---", "---"]))
        for name, relative, line in candidates:
            dead_lines.append(_row([_cell(_code(name)), _cell(_code(relative)), str(line)]))
    else:
        dead_lines.append("Кандидатов нет.")

    lines = [
        "# Сигнатуры объектов `src/`",
        "",
        NOTE,
        "",
        "## Сводка по файлам",
        "",
        *summary,
        *sections,
        *dead_lines,
        "",
    ]
    return "\n".join(lines)


def _check_output(document: str) -> int:
    """Compare generated markdown with the file on disk without writing it."""
    relative = _relative(OUTPUT_PATH)
    if not OUTPUT_PATH.exists():
        print(f"missing: {relative}", file=sys.stderr)
        print("run `python scripts/gen_signatures.py` to create it.", file=sys.stderr)
        return 1
    if OUTPUT_PATH.read_text(encoding="utf-8") != document:
        print(f"out of date: {relative}", file=sys.stderr)
        print("run `python scripts/gen_signatures.py` to update it.", file=sys.stderr)
        return 1
    print(f"up to date: {relative}")
    return 0


def main(argv: list[str]) -> int:
    """Write the signature document or verify it with --check."""
    unknown = [argument for argument in argv if argument != "--check"]
    if unknown:
        print(f"unknown argument: {unknown[0]}", file=sys.stderr)
        print("usage: python scripts/gen_signatures.py [--check]", file=sys.stderr)
        return 2

    totals = Totals()
    document = _build_markdown(_count_calls(), totals)
    if "--check" in argv:
        return _check_output(document)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(document, encoding="utf-8", newline="\n")
    print(f"files: {totals.files} | classes: {totals.classes} | functions: {totals.functions}")
    print(f"methods: {totals.methods} | dead-code candidates: {totals.candidates}")
    print(f"wrote {_relative(OUTPUT_PATH)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
