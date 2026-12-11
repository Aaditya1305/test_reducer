"""Find mutation points in a source file and build mutated code objects.

Mutants are identified by ``(file, index)`` where ``index`` is the position of
the mutation in a deterministic walk of the module's AST. Both the
orchestrating process and the pytest worker re-derive the same list from the
same source, so only the index needs to travel between processes.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from types import CodeType
from typing import Iterator, List, Optional, Sequence, Set, Tuple

from .operators import Operator, get_operators

PRAGMA = re.compile(r"#.*pragma:\s*no\s+mutate", re.IGNORECASE)
SKIP_FIELDS = {"annotation", "returns", "type_comment", "type_params", "decorator_list"}


@dataclass
class MutationPoint:
    index: int
    operator: str
    description: str
    line: int
    col: int
    end_line: int
    end_col: int
    #: Source lines that must execute for the mutant to be reached.
    lines: Tuple[int, ...]
    original: str
    replacement: str
    # --- private: where to splice the mutation in the tree -------------------
    _parent: ast.AST = field(repr=False, compare=False, default=None)
    _field: str = field(repr=False, compare=False, default="")
    _slot: Optional[int] = field(repr=False, compare=False, default=None)
    _node: ast.AST = field(repr=False, compare=False, default=None)
    _new: ast.AST = field(repr=False, compare=False, default=None)


def _is_docstring(stmt: ast.AST) -> bool:
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def _is_skipped_block(node: ast.AST) -> bool:
    """``if __name__ == "__main__":`` and ``if TYPE_CHECKING:`` blocks."""
    if not isinstance(node, ast.If):
        return False
    test = node.test
    if isinstance(test, (ast.Name, ast.Attribute)):
        name = test.id if isinstance(test, ast.Name) else test.attr
        return name == "TYPE_CHECKING"
    if isinstance(test, ast.Compare) and isinstance(test.left, ast.Name):
        return test.left.id == "__name__"
    return False


def _is_dunder_assign(node: ast.AST) -> bool:
    if isinstance(node, (ast.Assign, ast.AnnAssign)):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        return any(
            isinstance(t, ast.Name) and t.id.startswith("__") and t.id.endswith("__")
            for t in targets
        )
    return False


def _segment(source: str, node: ast.AST) -> str:
    try:
        text = ast.get_source_segment(source, node) or ""
    except Exception:  # pragma: no cover - defensive
        text = ""
    return text or _unparse(node)


def _unparse(node: ast.AST) -> str:
    if isinstance(node, ast.Pass):
        return "pass"
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover - defensive
        return type(node).__name__


class SourceModule:
    """A parsed source file and every mutant that can be derived from it."""

    def __init__(
        self,
        path: str,
        source: Optional[str] = None,
        operators: Optional[Sequence[Operator]] = None,
    ):
        self.path = path
        if source is None:
            with open(path, "r", encoding="utf-8") as fh:
                source = fh.read()
        self.source = source
        self.tree = ast.parse(source, filename=path)
        self.operators = list(operators) if operators is not None else get_operators()
        self.pragma_lines: Set[int] = {
            i for i, text in enumerate(source.splitlines(), start=1) if PRAGMA.search(text)
        }
        self.points: List[MutationPoint] = list(self._find())

    # -- discovery -----------------------------------------------------------
    def _find(self) -> Iterator[MutationPoint]:
        by_type = {}
        for op in self.operators:
            for t in op.node_types:
                by_type.setdefault(t, []).append(op)
        index = 0
        for parent, fname, slot, node, stmt in self._walk(self.tree, None, "", None, None):
            for op in by_type.get(type(node), ()):
                for new, description in op.mutate(node):
                    if getattr(new, "lineno", None) is None:
                        ast.copy_location(new, node)
                    ast.fix_missing_locations(new)
                    shown_old, shown_new = node, new
                    if isinstance(node, (ast.If, ast.While, ast.IfExp)) and hasattr(new, "test"):
                        shown_old, shown_new = node.test, new.test
                    lines = set(range(shown_old.lineno, (shown_old.end_lineno or shown_old.lineno) + 1))
                    if stmt is not None and not isinstance(stmt, (ast.If, ast.While)):
                        lines.add(stmt.lineno)
                    yield MutationPoint(
                        index=index,
                        operator=op.name,
                        description=description,
                        line=shown_old.lineno,
                        col=shown_old.col_offset,
                        end_line=shown_old.end_lineno or shown_old.lineno,
                        end_col=shown_old.end_col_offset or 0,
                        lines=tuple(sorted(lines)),
                        original=_segment(self.source, shown_old),
                        replacement=_unparse(shown_new),
                        _parent=parent,
                        _field=fname,
                        _slot=slot,
                        _node=node,
                        _new=new,
                    )
                    index += 1

    def _walk(self, node, parent, fname, slot, stmt):
        if _is_skipped_block(node) or _is_dunder_assign(node):
            return
        lineno = getattr(node, "lineno", None)
        if lineno in self.pragma_lines:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                return  # pragma on a def/class line skips the whole body
        elif not (isinstance(parent, ast.JoinedStr) and isinstance(node, ast.Constant)):
            if not (isinstance(parent, ast.Expr) and isinstance(node, ast.Constant)):
                if parent is not None:
                    yield parent, fname, slot, node, stmt
        if isinstance(node, ast.stmt):
            stmt = node
        for child_field, value in ast.iter_fields(node):
            if child_field in SKIP_FIELDS:
                continue
            if isinstance(value, list):
                for i, child in enumerate(value):
                    if not isinstance(child, ast.AST):
                        continue
                    if i == 0 and child_field == "body" and _is_docstring(child) and isinstance(
                        node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                    ):
                        continue
                    yield from self._walk(child, node, child_field, i, stmt)
            elif isinstance(value, ast.AST):
                yield from self._walk(value, node, child_field, None, stmt)

    # -- application ---------------------------------------------------------
    def _splice(self, point: MutationPoint, new: ast.AST) -> None:
        if point._slot is None:
            setattr(point._parent, point._field, new)
        else:
            getattr(point._parent, point._field)[point._slot] = new

    def mutated_code(self, index: int) -> CodeType:
        """Compile the module with mutation ``index`` applied."""
        point = self.points[index]
        self._splice(point, point._new)
        try:
            return compile(self.tree, self.path, "exec", dont_inherit=True)
        finally:
            self._splice(point, point._node)

    def mutated_source(self, index: int) -> str:
        """Source text of the mutant (for display; formatting is normalised)."""
        point = self.points[index]
        self._splice(point, point._new)
        try:
            return ast.unparse(self.tree)
        finally:
            self._splice(point, point._node)
