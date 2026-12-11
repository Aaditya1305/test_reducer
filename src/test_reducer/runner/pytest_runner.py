"""Run pytest in a subprocess, optionally with one mutant injected.

Every run is a fresh ``python -m pytest`` process with the worker plugin
loaded, so mutants never touch the files on disk and runs are safe to execute
in parallel.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from .base import Runner, RunnerError

PACKAGE_DIR = Path(__file__).resolve().parent.parent
EXIT_INVALID_MUTANT = 97


@dataclass
class RunResult:
    """Outcome of one pytest subprocess."""

    #: nodeid -> {"outcome", "duration", "path", "lines"}
    results: Dict[str, dict] = field(default_factory=dict)
    started: List[str] = field(default_factory=list)
    collect_errors: List[dict] = field(default_factory=list)
    global_lines: Dict[str, List[int]] = field(default_factory=dict)
    returncode: Optional[int] = None
    timed_out: bool = False
    invalid: bool = False
    wall: float = 0.0
    output: str = ""


@dataclass
class MutantOutcome:
    killers: List[str]
    timed_out: List[str]
    status_detail: str = ""
    #: tests that could not even run: import/collection broke, or pytest crashed
    crashed: List[str] = field(default_factory=list)
    error: bool = False
    invalid: bool = False


class PytestRunner(Runner):
    name = "pytest"

    def __init__(
        self,
        root: Path,
        python: str,
        pytest_args: Sequence[str] = (),
        test_paths: Sequence[str] = (),
        operators: Optional[Sequence[str]] = None,
        plugins: Sequence[str] = (),
    ):
        self.root = Path(root)
        self.python = python
        self.pytest_args = list(pytest_args)
        self.test_paths = list(test_paths)
        self.operators = list(operators) if operators else None
        self.plugins = list(plugins)
        self.workdir = Path(tempfile.mkdtemp(prefix="test-reducer-"))
        self._extra_args: List[str] = []
        self._env = self._build_env()

    # -- setup ---------------------------------------------------------------
    def _build_env(self) -> Dict[str, str]:
        # Make `test_reducer` importable in the target interpreter even when the
        # tool lives in another environment (pipx/uvx): expose just our package.
        shim = self.workdir / "shim"
        shim.mkdir()
        link = shim / "test_reducer"
        try:
            os.symlink(PACKAGE_DIR, link, target_is_directory=True)
        except OSError:  # pragma: no cover - e.g. Windows without symlink rights
            shutil.copytree(PACKAGE_DIR, link)
        env = dict(os.environ)
        env["PYTHONPATH"] = os.pathsep.join(p for p in (str(shim), env.get("PYTHONPATH", "")) if p)
        for key in ("TEST_REDUCER_OUT", "TEST_REDUCER_TARGETS", "TEST_REDUCER_SELECT", "TEST_REDUCER_MUTANT"):
            env.pop(key, None)
        return env

    def probe(self) -> None:
        """Check the interpreter and adapt to installed pytest plugins."""
        code = (
            "import importlib.util as u, json, sys;"
            "print(json.dumps({'version': list(sys.version_info[:2]),"
            " 'pytest': bool(u.find_spec('pytest')),"
            " 'xdist': bool(u.find_spec('xdist')),"
            " 'cov': bool(u.find_spec('pytest_cov'))}))"
        )
        try:
            out = subprocess.run(
                [self.python, "-c", code], cwd=self.root, env=self._env,
                capture_output=True, text=True, timeout=120,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise RunnerError(f"could not start Python interpreter {self.python!r}: {exc}")
        if out.returncode != 0:
            raise RunnerError(f"interpreter {self.python!r} failed:\n{out.stderr.strip()}")
        info = json.loads(out.stdout.strip().splitlines()[-1])
        if tuple(info["version"]) < (3, 9):
            raise RunnerError(f"{self.python} is Python {info['version']}; 3.9+ is required")
        if not info["pytest"]:
            raise RunnerError(
                f"pytest is not installed for {self.python}. Install it there "
                "(e.g. `pip install pytest`) or point --python at your project's venv."
            )
        if info["xdist"]:
            self._extra_args += ["-n", "0"]  # parallelism is ours; keep each run serial
        if info["cov"]:
            self._extra_args += ["--no-cov"]

    # -- running -------------------------------------------------------------
    def run(
        self,
        select: Optional[Sequence[str]] = None,
        paths: Optional[Sequence[str]] = None,
        targets: Optional[Sequence[str]] = None,
        mutant: Optional[dict] = None,
        timeout: Optional[float] = None,
    ) -> RunResult:
        fd, out_path = tempfile.mkstemp(suffix=".jsonl", dir=self.workdir)
        os.close(fd)
        env = dict(self._env)
        env["TEST_REDUCER_OUT"] = out_path
        tmp_files = [out_path]
        if targets is not None:
            tpath = out_path + ".targets.json"
            Path(tpath).write_text(json.dumps(list(targets)), encoding="utf-8")
            env["TEST_REDUCER_TARGETS"] = tpath
            tmp_files.append(tpath)
        if select is not None:
            spath = out_path + ".select"
            Path(spath).write_text("\n".join(select) + "\n", encoding="utf-8")
            env["TEST_REDUCER_SELECT"] = spath
            tmp_files.append(spath)
        if mutant is not None:
            env["TEST_REDUCER_MUTANT"] = json.dumps(
                dict(mutant, operators=self.operators, plugins=self.plugins)
            )
        quiet = ["--tb=no", "-q"] if mutant is not None else ["--tb=short"]
        cmd = [
            self.python, "-m", "pytest", "-p", "test_reducer.runner.worker",
            "-p", "no:cacheprovider", *quiet, *self._extra_args, *self.pytest_args,
            *(paths if paths is not None else self.test_paths),
        ]
        log_path = out_path + ".log"
        tmp_files.append(log_path)
        result = RunResult()
        start = time.monotonic()
        with open(log_path, "w", encoding="utf-8", errors="replace") as log:
            proc = subprocess.Popen(
                cmd, cwd=self.root, env=env, stdout=log, stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL, start_new_session=(os.name != "nt"),
            )
            try:
                result.returncode = proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                result.timed_out = True
                _kill(proc)
        result.wall = time.monotonic() - start
        result.output = Path(log_path).read_text(encoding="utf-8", errors="replace")[-6000:]
        result.invalid = result.returncode == EXIT_INVALID_MUTANT
        _parse_events(out_path, result)
        for f in tmp_files:
            try:
                os.unlink(f)
            except OSError:
                pass
        return result

    def run_mutant(self, file: str, index: int, tests: Sequence[str], test_paths: Dict[str, str],
                   timeout: float) -> MutantOutcome:
        """Run ``tests`` against one mutant until every test has an outcome.

        If the run hangs, the test that was executing is blamed (a timeout
        counts as a kill) and the remaining tests are run again.
        """
        pending = list(tests)
        killers: List[str] = []
        timed_out: List[str] = []
        crashed: List[str] = []
        detail = ""
        while pending:
            paths = sorted({test_paths[t] for t in pending})
            res = self.run(select=pending, paths=paths, mutant={"file": file, "index": index},
                           timeout=timeout)
            if res.invalid:
                return MutantOutcome([], [], "mutant does not compile", invalid=True)
            wanted = set(pending)
            done = set()
            for nodeid, data in res.results.items():
                if nodeid in wanted:
                    done.add(nodeid)
                    if data["outcome"] == "failed":
                        killers.append(nodeid)
            if res.collect_errors:
                errored = _errored_tests(pending, done, res.collect_errors, test_paths, self.root)
                crashed.extend(errored)
                done.update(errored)
                detail = detail or "breaks import/collection"
            if res.timed_out:
                hung = [t for t in res.started if t in wanted and t not in done]
                if hung:
                    timed_out.append(hung[-1])
                    done.add(hung[-1])
                elif not done:
                    crashed.extend(pending)  # hung at import time, before any test started
                    detail = "import hangs"
                    break
            elif not done:
                if res.returncode in (0, 5):
                    return MutantOutcome(killers, timed_out, "selected tests were not collected", error=True)
                crashed.extend(pending)  # pytest crashed, e.g. conftest import failed
                detail = detail or f"pytest exited with code {res.returncode}"
                break
            # Re-run whatever did not get a verdict (after a hang, or `-x` in addopts).
            pending = [t for t in pending if t not in done]
        return MutantOutcome(sorted(set(killers)), timed_out, detail, crashed=sorted(set(crashed)))

    def cleanup(self) -> None:
        shutil.rmtree(self.workdir, ignore_errors=True)


def _kill(proc: subprocess.Popen) -> None:
    try:
        if os.name != "nt":
            os.killpg(proc.pid, signal.SIGKILL)
        else:  # pragma: no cover
            proc.kill()
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:  # pragma: no cover
        pass


def _parse_events(path: str, result: RunResult) -> None:
    try:
        fh = open(path, "r", encoding="utf-8")
    except OSError:
        return
    with fh:
        for raw in fh:
            try:
                ev = json.loads(raw)
            except ValueError:
                continue  # partially written line from a killed process
            kind = ev.get("event")
            if kind == "start":
                result.started.append(ev["nodeid"])
            elif kind == "result":
                result.results[ev["nodeid"]] = ev
            elif kind == "collect_error":
                result.collect_errors.append(ev)
            elif kind == "global_lines":
                result.global_lines = ev["lines"]
            elif kind == "invalid":
                result.invalid = True


def _errored_tests(pending, done, errors, test_paths, root) -> List[str]:
    """Tests that could not run because their module failed to collect."""
    bad_files = set()
    for err in errors:
        nodeid = err.get("nodeid") or ""
        if not nodeid or nodeid == ".":
            return [t for t in pending if t not in done]
        bad_files.add(os.path.realpath(os.path.join(root, nodeid.split("::")[0])))
    out = []
    for t in pending:
        if t in done:
            continue
        p = os.path.realpath(test_paths[t])
        if p in bad_files or any(p.startswith(b + os.sep) for b in bad_files):
            out.append(t)
    return out


def default_python(root: Path) -> str:
    """Pick the interpreter that most likely has the project's dependencies."""
    venv = os.environ.get("VIRTUAL_ENV")
    candidates = []
    if venv:
        candidates.append(Path(venv))
    candidates += [root / ".venv", root / "venv"]
    for base in candidates:
        for rel in ("bin/python", "Scripts/python.exe"):
            exe = base / rel
            if exe.exists():
                return str(exe)
    return sys.executable
