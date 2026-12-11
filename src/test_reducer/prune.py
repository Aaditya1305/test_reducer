"""Delete redundant tests from the test files.

Works on whole test functions/methods, located by name with the AST (not by
line numbers), so it is robust to edits made after the analysis. A
parametrized test is removed only when *every* case is redundant; otherwise
the redundant cases are listed for you to drop by hand.
"""

from __future__ import annotations

import ast
import difflib
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .model import REDUNDANT, Report

_PARAM = re.compile(r"\[.*\]$")


@dataclass
class FileChange:
    path: Path
    old: str
    new: str
    #: removed test functions/methods (qualified names)
    removed: List[str] = field(default_factory=list)
    #: number of collected test cases (node ids) those functions represent
    cases: int = 0
    delete_file: bool = False

    def diff(self, root: Path) -> str:
        rel = self.path.relative_to(root).as_posix() if self.path.is_relative_to(root) else str(self.path)
        new_lines = [] if self.delete_file else self.new.splitlines(keepends=True)
        return "".join(difflib.unified_diff(
            self.old.splitlines(keepends=True), new_lines,
            fromfile=f"a/{rel}", tofile="/dev/null" if self.delete_file else f"b/{rel}",
        ))


@dataclass
class PrunePlan:
    changes: List[FileChange] = field(default_factory=list)
    #: (node id, reason) for redundant tests that cannot be removed automatically
    skipped: List[Tuple[str, str]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def removed_count(self) -> int:
        return sum(len(c.removed) for c in self.changes)

    @property
    def cases_count(self) -> int:
        return sum(c.cases for c in self.changes)

    def apply(self) -> None:
        for c in self.changes:
            if c.delete_file:
                c.path.unlink()
            else:
                c.path.write_text(c.new, encoding="utf-8")


def _split(nodeid: str) -> Tuple[str, Tuple[str, ...], bool]:
    parts = nodeid.split("::")
    last = parts[-1]
    param = bool(_PARAM.search(last))
    parts[-1] = _PARAM.sub("", last)
    return parts[0], tuple(parts[1:]), param


def plan_prune(report: Report) -> PrunePlan:
    root = Path(report.root)
    plan = PrunePlan()
    # (file, qualname) -> statuses of every collected case
    groups: Dict[Tuple[str, Tuple[str, ...]], List[Tuple[str, str]]] = {}
    for t in report.tests.values():
        _, qual, _ = _split(t.nodeid)
        groups.setdefault((t.file, qual), []).append((t.nodeid, t.status))

    by_file: Dict[str, List[Tuple[str, ...]]] = {}
    n_cases: Dict[Tuple[str, Tuple[str, ...]], int] = {}
    for (file, qual), cases in groups.items():
        redundant = [n for n, s in cases if s == REDUNDANT]
        if not redundant:
            continue
        if len(redundant) < len(cases):
            for n in redundant:
                plan.skipped.append((n, "other parametrized cases of this test are kept; drop this case by hand"))
            continue
        by_file.setdefault(file, []).append(qual)
        n_cases[(file, qual)] = len(cases)

    created = _parse_time(report.created)
    for file, quals in sorted(by_file.items()):
        path = root / file
        if not path.exists():
            plan.warnings.append(f"{file} no longer exists")
            continue
        if created and datetime.fromtimestamp(path.stat().st_mtime).astimezone() > created:
            plan.warnings.append(f"{file} changed after the analysis; re-run `test-reducer` to be safe")
        change, missing = _remove(path, quals)
        for q in missing:
            plan.skipped.append((f"{file}::{'::'.join(q)}", "definition not found (inherited or generated test?)"))
        if change is not None:
            change.cases = sum(n_cases[(file, q)] for q in quals if q not in missing)
            plan.changes.append(change)
    return plan


def _parse_time(value: str) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None


def _find(body: List[ast.stmt], qual: Tuple[str, ...]) -> Optional[ast.stmt]:
    for node in body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == qual[0]:
            if len(qual) == 1:
                return node
            if isinstance(node, ast.ClassDef):
                return _find(node.body, qual[1:])
    return None


def _span(node: ast.stmt) -> Tuple[int, int]:
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return start, node.end_lineno or node.lineno


def _remove(path: Path, quals: List[Tuple[str, ...]]) -> Tuple[Optional[FileChange], List[Tuple[str, ...]]]:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source)
    targets: Set[int] = set()
    removed, missing = [], []
    nodes: Dict[int, ast.stmt] = {}
    for q in quals:
        node = _find(tree.body, q)
        if node is None:
            missing.append(q)
            continue
        targets.add(id(node))
        nodes[id(node)] = node
        removed.append("::".join(q))
    if not targets:
        return None, missing

    # A class left with nothing but a docstring/pass is removed as a whole.
    def collapse(body: List[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, ast.ClassDef) and id(node) not in targets:
                collapse(node.body)
                rest = [
                    n for n in node.body
                    if id(n) not in targets and not isinstance(n, ast.Pass)
                    and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))
                ]
                if not rest and any(id(n) in targets for n in node.body):
                    targets.add(id(node))
                    nodes[id(node)] = node

    collapse(tree.body)
    lines = source.splitlines(keepends=True)
    drop: Set[int] = set()
    for node_id in targets:
        start, end = _span(nodes[node_id])
        drop.update(range(start, end + 1))
    kept = [line for i, line in enumerate(lines, start=1) if i not in drop]
    new = re.sub(r"\n{3,}(?=\S)", "\n\n\n", "".join(kept)).rstrip("\n") + "\n"
    new = re.sub(r"(\n[ \t]*\n)(?:[ \t]*\n)+(?=[ \t]+\S)", r"\1", new)  # max 1 blank line inside classes
    remaining = ast.parse(new)
    has_defs = any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) for n in remaining.body)
    return FileChange(path=path, old=source, new=new, removed=removed, delete_file=not has_defs), missing
