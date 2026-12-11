"""pytest plugin that runs *inside* each test subprocess.

It is loaded explicitly with ``-p test_reducer.runner.worker`` and is driven by
environment variables set by :mod:`test_reducer.runner.pytest_runner`:

``TEST_REDUCER_OUT``      JSON-lines file the plugin appends events to.
``TEST_REDUCER_TARGETS``  JSON file listing source files to record coverage for.
``TEST_REDUCER_SELECT``   File with one node id per line; other tests are deselected.
``TEST_REDUCER_MUTANT``   JSON ``{"file", "index", "operators", "plugins"}``; the
                          module is imported with that mutation applied.

This module must stay dependency-free and import nothing heavy at import time:
it runs in the user's environment, possibly under a different interpreter.
"""

from __future__ import annotations

import importlib
import importlib.machinery
import json
import os
import sys
import threading

import pytest

_OUT = os.environ.get("TEST_REDUCER_OUT")
_TARGETS = os.environ.get("TEST_REDUCER_TARGETS")
_SELECT = os.environ.get("TEST_REDUCER_SELECT")
_MUTANT = os.environ.get("TEST_REDUCER_MUTANT")

EXIT_INVALID_MUTANT = 97


class _Events:
    def __init__(self, path):
        self._fh = open(path, "a", encoding="utf-8")

    def emit(self, event, **data):
        data["event"] = event
        self._fh.write(json.dumps(data) + "\n")
        self._fh.flush()


_events = _Events(_OUT) if _OUT else None


# --------------------------------------------------------------------------- #
# Per-test line coverage                                                       #
# --------------------------------------------------------------------------- #
class LineCollector:
    """Records which lines of the target files each test executes.

    Uses ``sys.monitoring`` (Python 3.12+, near-zero overhead: each line is
    reported once per test) and falls back to ``sys.settrace``.
    """

    def __init__(self, targets):
        self.targets = {os.path.realpath(t) for t in targets}
        self._resolved = {}
        self.bucket = set()
        self._tool = None

    def _resolve(self, filename):
        try:
            return self._resolved[filename]
        except KeyError:
            real = None
            if filename and not filename.startswith("<"):
                candidate = os.path.realpath(filename)
                if candidate in self.targets:
                    real = candidate
            self._resolved[filename] = real
            return real

    def start(self):
        mon = getattr(sys, "monitoring", None)
        if mon is not None:
            for tool in (4, 3, mon.PROFILER_ID, mon.OPTIMIZER_ID):
                try:
                    mon.use_tool_id(tool, "test-reducer")
                except ValueError:
                    continue
                self._tool = tool
                mon.register_callback(tool, mon.events.LINE, self._on_line)
                mon.set_events(tool, mon.events.LINE)
                return
        sys.settrace(self._trace)
        threading.settrace(self._trace)

    def switch(self, bucket):
        self.bucket = bucket
        if self._tool is not None:
            sys.monitoring.restart_events()
        else:
            sys.settrace(self._trace)  # re-arm in case something replaced it

    # sys.monitoring callback
    def _on_line(self, code, line):
        real = self._resolve(code.co_filename)
        if real is not None:
            self.bucket.add((real, line))
        return sys.monitoring.DISABLE

    # sys.settrace callbacks
    def _trace(self, frame, event, arg):
        if event != "call":
            return None
        real = self._resolve(frame.f_code.co_filename)
        if real is None:
            return None
        collector = self

        def local(frame, event, arg):
            if event == "line":
                collector.bucket.add((real, frame.f_lineno))
            return local

        return local


def _group(bucket):
    out = {}
    for path, line in bucket:
        out.setdefault(path, []).append(line)
    return {p: sorted(lines) for p, lines in out.items()}


_collector = None
_global_lines = set()
if _TARGETS:
    with open(_TARGETS, "r", encoding="utf-8") as _fh:
        _collector = LineCollector(json.load(_fh))
    _collector.bucket = _global_lines
    _collector.start()


# --------------------------------------------------------------------------- #
# Mutant injection                                                             #
# --------------------------------------------------------------------------- #
class _MutantLoader(importlib.machinery.SourceFileLoader):
    def __init__(self, fullname, path, code):
        super().__init__(fullname, path)
        self._code = code

    def get_code(self, fullname):
        return self._code


class _MutantFinder:
    """Meta-path finder that serves the mutated code object for one file."""

    def __init__(self, path, code):
        self.path = os.path.realpath(path)
        self.code = code
        base = os.path.basename(self.path)
        stem = base[:-3] if base.endswith(".py") else base
        self.name = os.path.basename(os.path.dirname(self.path)) if stem == "__init__" else stem

    def find_spec(self, fullname, path=None, target=None):
        if fullname.rpartition(".")[2] != self.name:
            return None
        for finder in sys.meta_path:
            if finder is self:
                continue
            find_spec = getattr(finder, "find_spec", None)
            if find_spec is None:
                continue
            spec = find_spec(fullname, path, target)
            if spec is None:
                continue
            if spec.origin and os.path.realpath(spec.origin) == self.path:
                spec.loader = _MutantLoader(fullname, spec.origin, self.code)
            return spec
        return None

    def invalidate_caches(self):
        pass


def _install_mutant(spec):
    from test_reducer.mutation import SourceModule, get_operators

    for plugin in spec.get("plugins") or []:
        importlib.import_module(plugin)
    module = SourceModule(spec["file"], operators=get_operators(spec.get("operators")))
    try:
        code = module.mutated_code(spec["index"])
    except (SyntaxError, ValueError) as exc:
        if _events:
            _events.emit("invalid", error=str(exc))
        os._exit(EXIT_INVALID_MUTANT)
    finder = _MutantFinder(spec["file"], code)
    sys.meta_path.insert(0, finder)
    # Already imported (e.g. by another plugin)? Reload it as the mutant.
    for mod in list(sys.modules.values()):
        filename = getattr(mod, "__file__", None)
        if filename and os.path.realpath(filename) == finder.path and mod.__name__ != __name__:
            importlib.reload(mod)


if _MUTANT:
    _install_mutant(json.loads(_MUTANT))


# --------------------------------------------------------------------------- #
# pytest hooks                                                                 #
# --------------------------------------------------------------------------- #
_outcomes = {}


def pytest_collectreport(report):
    if report.failed and _events:
        _events.emit("collect_error", nodeid=report.nodeid, message=str(report.longrepr)[-2000:])


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(session, config, items):
    if not _SELECT:
        return
    with open(_SELECT, "r", encoding="utf-8") as fh:
        wanted = {line.rstrip("\n") for line in fh if line.strip()}
    keep, drop = [], []
    for item in items:
        (keep if item.nodeid in wanted else drop).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
    items[:] = keep


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    if _events:
        _events.emit("start", nodeid=item.nodeid)
    bucket = set()
    if _collector is not None:
        _collector.switch(bucket)
    _outcomes[item.nodeid] = ["passed", 0.0]
    yield
    if _collector is not None:
        _collector.switch(_global_lines)
    outcome, duration = _outcomes.pop(item.nodeid, ["passed", 0.0])
    if _events:
        path = str(getattr(item, "path", None) or item.fspath)
        _events.emit(
            "result",
            nodeid=item.nodeid,
            path=path,
            outcome=outcome,
            duration=duration,
            lines=_group(bucket) if _collector is not None else None,
        )


def pytest_runtest_logreport(report):
    state = _outcomes.get(report.nodeid)
    if state is None:
        return
    state[1] += getattr(report, "duration", 0.0) or 0.0
    if report.failed:
        state[0] = "failed"
    elif report.skipped and state[0] == "passed":
        state[0] = "skipped"


def pytest_sessionfinish(session, exitstatus):
    if _events:
        if _collector is not None:
            _events.emit("global_lines", lines=_group(_global_lines))
        _events.emit("finish", exitstatus=int(exitstatus))
