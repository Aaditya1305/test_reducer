"""``pytest --reduced``: run only the tests test-reducer kept.

Registered through the ``pytest11`` entry point, so it is available as soon as
test-reducer is installed. It does nothing unless ``--reduced`` is passed.
Tests that did not exist at analysis time are always run.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest


def pytest_addoption(parser):
    group = parser.getgroup("test-reducer")
    group.addoption(
        "--reduced", action="store_true", default=False,
        help="run only the minimal test set computed by `test-reducer` (deselect redundant tests)",
    )
    group.addoption(
        "--reduced-report", default=None, metavar="PATH",
        help="report to use with --reduced (default: .test-reducer/report.json)",
    )


@pytest.hookimpl(trylast=True)
def pytest_collection_modifyitems(session, config, items):
    if not config.getoption("reduced"):
        return
    path = config.getoption("reduced_report")
    report = Path(path) if path else Path(config.rootpath) / ".test-reducer" / "report.json"
    if not report.exists():
        raise pytest.UsageError(f"--reduced: {report} not found; run `test-reducer` first")
    data = json.loads(report.read_text(encoding="utf-8"))
    redundant = {nodeid for nodeid, t in data["tests"].items() if t.get("status") == "redundant"}
    keep, drop = [], []
    for item in items:
        (drop if item.nodeid in redundant else keep).append(item)
    if drop:
        config.hook.pytest_deselected(items=drop)
        items[:] = keep


def pytest_report_header(config):
    if config.getoption("reduced"):
        return "test-reducer: running the reduced suite (--reduced)"
