"""pytest plugin that runs *inside* each test subprocess.

It is loaded explicitly with ``-p test_reducer.runner.worker`` and is driven by
environment variables set by :mod:`test_reducer.runner.pytest_runner`:

``TEST_REDUCER_OUT``      JSON-lines file the plugin appends events to.
``TEST_REDUCER_TARGETS``  JSON file listing source files to record coverage for.
``TEST_REDUCER_SELECT``   File with one node id per line; other tests are deselected.
``TEST_REDUCER_MUTANT``   JSON ``{"file", "source"}``: import ``file`` from the
                          mutant source text written by the orchestrator.
``TEST_REDUCER_SERVER``   Fork-server mode: after collection, read jobs from
                          ``TEST_REDUCER_CMD_FD`` and fork a child per mutant.

This module must stay dependency-free and import nothing heavy at import time:
it runs in the user's environment, possibly under a different interpreter.
"""

from __future__ import annotations

import importlib.machinery
import json
import os
import signal
import sys
import threading
import time

import pytest

_OUT = os.environ.get("TEST_REDUCER_OUT")
_TARGETS = os.environ.get("TEST_REDUCER_TARGETS")
_SELECT = os.environ.get("TEST_REDUCER_SELECT")
_MUTANT = os.environ.get("TEST_REDUCER_MUTANT")
_SERVER = os.environ.get("TEST_REDUCER_SERVER")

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


def _compile_mutant(spec):
    """Compile the mutant source the orchestrator wrote (line numbers match the original)."""
    with open(spec["source"], "r", encoding="utf-8") as fh:
        text = fh.read()
    try:
        return compile(text, spec["file"], "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as exc:
        if _events:
            _events.emit("invalid", error=str(exc))
        return None


def _loaded_module(path):
    for mod in list(sys.modules.values()):
        filename = getattr(mod, "__file__", None)
        if filename and os.path.realpath(filename) == path:
            return mod
    return None


def _install_import_hook(spec, code):
    """Serve the mutant on import. Returns False if the module is already imported."""
    finder = _MutantFinder(spec["file"], code)
    if _loaded_module(finder.path) is not None:
        return False
    sys.meta_path.insert(0, finder)
    return True


if _MUTANT:
    _spec = json.loads(_MUTANT)
    _code = _compile_mutant(_spec)
    if _code is None:
        os._exit(EXIT_INVALID_MUTANT)
    if not _install_import_hook(_spec, _code):
        # Imported before this plugin (e.g. by another plugin): re-execute it as the mutant.
        _mod = _loaded_module(os.path.realpath(_spec["file"]))
        exec(_code, _mod.__dict__)


# --------------------------------------------------------------------------- #
# Fork server: collect once, fork a child per mutant, hot-patch function code   #
# --------------------------------------------------------------------------- #
def _function_index(paths):
    """(file, name, first line) -> live function objects, for every target file."""
    import gc
    import types

    index = {}
    resolved = {}
    for obj in gc.get_objects():
        if type(obj) is not types.FunctionType:
            continue
        code = obj.__code__
        fn = code.co_filename
        real = resolved.get(fn)
        if real is None:
            real = resolved[fn] = os.path.realpath(fn) if fn and not fn.startswith("<") else ""
        if real in paths:
            index.setdefault((real, code.co_name, code.co_firstlineno), []).append(obj)
    return index


def _find_code(code, name, firstlineno):
    """Outermost code object called ``name`` starting at ``firstlineno``."""
    queue = [code]
    while queue:
        current = queue.pop(0)
        for const in current.co_consts:
            if hasattr(const, "co_code"):
                if const.co_name == name and const.co_firstlineno == firstlineno:
                    return const
                queue.append(const)
    return None


def _apply_in_child(job, functions):
    """Make the mutant live in this (forked) process. Returns how, or why not."""
    path = os.path.realpath(job["file"])
    code = _compile_mutant(job)
    if code is None:
        return "invalid"
    if _loaded_module(path) is None:
        sys.meta_path.insert(0, _MutantFinder(path, code))
        return "import-hook"
    scope = job.get("scope")
    if not scope:
        return "unpatchable"  # runs at import time and the module is already imported
    name, first = scope
    targets = functions.get((path, name, first))
    new_code = _find_code(code, name, first)
    if not targets or new_code is None:
        return "unpatchable"
    for func in targets:
        try:
            func.__code__ = new_code
        except ValueError:  # e.g. closure variables changed
            return "unpatchable"
    return "patched"


def _wait(pid, timeout):
    deadline = time.monotonic() + timeout
    delay = 0.0005
    while True:
        done, status = os.waitpid(pid, os.WNOHANG)
        if done:
            return False
        if time.monotonic() > deadline:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
            os.waitpid(pid, 0)
            return True
        time.sleep(delay)
        delay = min(delay * 2, 0.02)


def _serve(session):
    global _events
    items = {item.nodeid: item for item in session.items}
    targets = set(json.loads(os.environ.get("TEST_REDUCER_SERVER_FILES", "[]")))
    functions = _function_index(targets)
    commands = os.fdopen(int(os.environ["TEST_REDUCER_CMD_FD"]), "r", encoding="utf-8")
    replies = os.fdopen(int(os.environ["TEST_REDUCER_REPLY_FD"]), "w", encoding="utf-8")
    replies.write(json.dumps({"ready": True, "tests": len(items)}) + "\n")
    replies.flush()
    for line in commands:
        job = json.loads(line)
        sys.stdout.flush()
        sys.stderr.flush()
        pid = os.fork()
        if pid == 0:  # child: apply the mutant, run the tests, report, vanish
            try:
                _events = _Events(job["out"])
                how = _apply_in_child(job, functions)
                _events.emit("applied", how=how)
                if how in ("patched", "import-hook"):
                    selected = [items[n] for n in job["select"] if n in items]
                    for i, item in enumerate(selected):
                        nxt = selected[i + 1] if i + 1 < len(selected) else None
                        item.config.hook.pytest_runtest_protocol(item=item, nextitem=nxt)
                    _events.emit("finish", exitstatus=0)
            except BaseException as exc:  # noqa: BLE001 - nothing may escape a forked child
                try:
                    _events.emit("crash", error=repr(exc)[:500])
                except Exception:
                    pass
            finally:
                os._exit(0)
        timed_out = _wait(pid, job["timeout"])
        replies.write(json.dumps({"job": job["out"], "timed_out": timed_out}) + "\n")
        replies.flush()
    return True


# --------------------------------------------------------------------------- #
# pytest hooks                                                                 #
# --------------------------------------------------------------------------- #
_outcomes = {}
_rootpath = [None]


def pytest_configure(config):
    _rootpath[0] = str(config.rootpath)
    config.addinivalue_line("markers", "keep: test-reducer never marks this test redundant")


def pytest_collectreport(report):
    if report.failed and _events:
        file = report.nodeid.split("::")[0]
        path = os.path.join(_rootpath[0], file) if (_rootpath[0] and file and file != ".") else None
        _events.emit("collect_error", nodeid=report.nodeid, path=path, message=str(report.longrepr)[-2000:])


@pytest.hookimpl(tryfirst=True)
def pytest_runtestloop(session):
    if _SERVER:
        return _serve(session)
    return None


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
            keep=item.get_closest_marker("keep") is not None,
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
