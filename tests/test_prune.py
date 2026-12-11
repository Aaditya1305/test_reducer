import textwrap

from test_reducer.model import KEPT, REDUNDANT, Report, Summary, TestResult
from test_reducer.prune import plan_prune


def _report(root, statuses):
    tests = {
        nodeid: TestResult(nodeid=nodeid, file=nodeid.split("::")[0], outcome="passed", status=status)
        for nodeid, status in statuses.items()
    }
    return Report(root=str(root), sources=[], tests=tests, mutants=[], summary=Summary())


def test_prune_functions_methods_classes_and_parametrized_cases(tmp_path):
    (tmp_path / "test_a.py").write_text(textwrap.dedent('''
        import pytest


        def test_keep():
            assert True


        @pytest.mark.slow
        def test_drop():
            assert True


        class TestGroup:
            """Docstring only stays if a test stays."""

            def test_one(self):
                assert True

            def test_two(self):
                assert True


        @pytest.mark.parametrize("x", [1, 2])
        def test_param(x):
            assert x
    ''').lstrip())
    (tmp_path / "test_b.py").write_text("def test_only():\n    assert True\n")
    report = _report(tmp_path, {
        "test_a.py::test_keep": KEPT,
        "test_a.py::test_drop": REDUNDANT,
        "test_a.py::TestGroup::test_one": REDUNDANT,
        "test_a.py::TestGroup::test_two": REDUNDANT,
        "test_a.py::test_param[1]": KEPT,
        "test_a.py::test_param[2]": REDUNDANT,
        "test_b.py::test_only": REDUNDANT,
    })

    plan = plan_prune(report)
    assert plan.skipped == [("test_a.py::test_param[2]", "other parametrized cases of this test are kept; drop this case by hand")]
    plan.apply()

    remaining = (tmp_path / "test_a.py").read_text()
    assert "def test_keep" in remaining and "def test_param" in remaining
    assert "test_drop" not in remaining and "pytest.mark.slow" not in remaining
    assert "TestGroup" not in remaining  # emptied class removed entirely
    assert not (tmp_path / "test_b.py").exists()  # nothing left: file deleted
    compile(remaining, "test_a.py", "exec")
