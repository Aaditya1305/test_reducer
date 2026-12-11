"""Configuration: defaults < ``[tool.test-reducer]`` in pyproject.toml < CLI flags."""

from __future__ import annotations

import fnmatch
import os
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional

TEST_FILE_PATTERNS = ("test_*.py", "*_test.py", "conftest.py")
TEST_DIR_NAMES = {"tests", "test", "testing"}
NON_SOURCE_DIRS = TEST_DIR_NAMES | {
    "docs", "doc", "examples", "example", "scripts", "build", "dist", "venv", "env",
    "node_modules", "site-packages", "benchmarks", "benchmark", "migrations",
}
NON_SOURCE_FILES = {"setup.py", "conftest.py", "noxfile.py", "fabfile.py", "tasks.py", "manage.py"}


class ConfigError(ValueError):
    pass


@dataclass
class Config:
    root: Path = field(default_factory=Path.cwd)
    #: Source files/directories to mutate (auto-detected when empty).
    source: List[str] = field(default_factory=list)
    #: Test paths passed to pytest (pytest's own discovery when empty).
    tests: List[str] = field(default_factory=list)
    #: Glob patterns (relative to root) of source files to skip.
    exclude: List[str] = field(default_factory=list)
    #: Mutation operators to use (default set when empty).
    operators: List[str] = field(default_factory=list)
    #: Modules to import that register custom operators/reporters/strategies.
    plugins: List[str] = field(default_factory=list)
    #: Interpreter that has your project's dependencies installed.
    python: Optional[str] = None
    #: Extra arguments for every pytest invocation.
    pytest_args: List[str] = field(default_factory=list)
    jobs: int = 0
    #: Also keep every source line covered by the full suite covered.
    keep_coverage: bool = True
    #: "count" (fewest tests) or "time" (fastest suite).
    optimize: str = "count"
    strategy: str = "greedy"
    timeout_factor: float = 5.0
    #: Seconds added to every mutant timeout (absorbs interpreter start-up jitter).
    timeout_grace: float = 5.0
    #: Analyse a random sample of mutants (faster, slightly less precise).
    max_mutants: Optional[int] = None
    seed: int = 0
    #: Run every mutant in a fresh process instead of the fork server (slower, safest).
    isolate: bool = False
    #: Baseline repetitions; tests whose outcome changes are flaky and left alone.
    baseline_runs: int = 2
    #: Re-run the reduced suite against the mutants that removed tests killed.
    verify: bool = True
    #: Node-id globs of tests that must never be removed (also: @pytest.mark.keep).
    keep: List[str] = field(default_factory=list)
    #: Only tests in files changed since this git ref are candidates for removal.
    since: Optional[str] = None
    #: Exit non-zero when the mutation score is below this percentage.
    fail_under: Optional[float] = None
    output_dir: str = ".test-reducer"

    # -- loading -------------------------------------------------------------
    @classmethod
    def load(cls, root: Optional[Path] = None, overrides: Optional[Dict[str, Any]] = None) -> "Config":
        root = Path(root or Path.cwd()).resolve()
        values: Dict[str, Any] = {}
        values.update(read_pyproject(root))
        values.update({k: v for k, v in (overrides or {}).items() if v is not None})
        known = {f.name for f in fields(cls)}
        unknown = sorted(set(values) - known)
        if unknown:
            raise ConfigError(f"unknown [tool.test-reducer] option(s): {', '.join(unknown)}")
        for key in ("source", "tests", "exclude", "operators", "plugins", "pytest_args", "keep"):
            if isinstance(values.get(key), str):
                values[key] = values[key].split() if key == "pytest_args" else [values[key]]
        values["root"] = root
        cfg = cls(**values)
        if cfg.optimize not in ("count", "time"):
            raise ConfigError("optimize must be 'count' or 'time'")
        if cfg.baseline_runs < 1:
            raise ConfigError("baseline_runs must be at least 1")
        if cfg.jobs <= 0:
            cfg.jobs = max(1, os.cpu_count() or 1)
        return cfg

    @property
    def output_path(self) -> Path:
        return self.root / self.output_dir

    @property
    def report_path(self) -> Path:
        return self.output_path / "report.json"

    # -- discovery -----------------------------------------------------------
    def source_roots(self) -> List[str]:
        return self.source or detect_sources(self.root)

    def source_files(self) -> List[Path]:
        roots = self.source_roots()
        if not roots:
            raise ConfigError(
                "could not detect your source code; pass --source PATH "
                "(or set `source` under [tool.test-reducer] in pyproject.toml)"
            )
        files: List[Path] = []
        for entry in roots:
            path = (self.root / entry).resolve()
            if path.is_file():
                files.append(path)
            elif path.is_dir():
                files.extend(_walk_py(path))
            else:
                raise ConfigError(f"source path does not exist: {entry}")
        out = []
        for f in sorted(set(files)):
            rel = _rel(f, self.root)
            if any(fnmatch.fnmatch(rel, pat) for pat in self.exclude):
                continue
            out.append(f)
        return out


def _rel(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _is_test_file(name: str) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in TEST_FILE_PATTERNS)


def _walk_py(directory: Path) -> List[Path]:
    found = []
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith((".", "__pycache__")) and d not in TEST_DIR_NAMES
        )
        for name in sorted(filenames):
            if name.endswith(".py") and not _is_test_file(name):
                found.append(Path(dirpath) / name)
    return found


def detect_sources(root: Path) -> List[str]:
    """Guess the code under test: ``src/*`` or top-level packages/modules."""
    src = root / "src"
    base = src if src.is_dir() else root
    found = []
    for entry in sorted(base.iterdir()):
        name = entry.name
        if name.startswith((".", "_")) or name in NON_SOURCE_DIRS:
            continue
        if entry.is_dir():
            if (entry / "__init__.py").exists() or (base is src and any(entry.glob("*.py"))):
                found.append(_rel(entry, root))
        elif name.endswith(".py") and name not in NON_SOURCE_FILES and not _is_test_file(name):
            found.append(_rel(entry, root))
    return found


def read_pyproject(root: Path) -> Dict[str, Any]:
    path = root / "pyproject.toml"
    if not path.exists():
        return {}
    try:
        import tomllib  # type: ignore[import-not-found]
    except ImportError:  # Python < 3.11
        try:
            import tomli as tomllib  # type: ignore[no-redef]
        except ImportError:
            return {}
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    section = data.get("tool", {}).get("test-reducer") or data.get("tool", {}).get("test_reducer") or {}
    return {k.replace("-", "_"): v for k, v in section.items()}
