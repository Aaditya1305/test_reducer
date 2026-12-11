import sys
import textwrap
from pathlib import Path

import pytest

from test_reducer import Config


@pytest.fixture
def make_project(tmp_path):
    """Write ``{relative path: source}`` into a fresh project directory."""

    def make(files):
        for rel, text in files.items():
            path = tmp_path / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text).lstrip(), encoding="utf-8")
        (tmp_path / "pytest.ini").write_text("[pytest]\npythonpath = .\n", encoding="utf-8")
        return tmp_path

    return make


@pytest.fixture
def config_for():
    def make(root: Path, **overrides):
        overrides.setdefault("python", sys.executable)
        overrides.setdefault("jobs", 4)
        overrides.setdefault("timeout_grace", 2.0)
        return Config.load(root, overrides)

    return make
