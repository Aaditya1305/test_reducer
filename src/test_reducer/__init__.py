"""test-reducer: keep the tests that matter, delete the rest.

Mutation testing tells you which tests actually catch bugs. test-reducer uses
that to find the smallest subset of your suite that catches every bug the
full suite catches, and explains why each other test is redundant.

Python API::

    from test_reducer import Config, analyze

    report = analyze(Config.load("path/to/project"))
    for test in report.redundant:
        print(test.nodeid, "->", test.reason)
"""

__version__ = "0.1.0"


def __getattr__(name):  # lazy: keep `import test_reducer` cheap inside test workers
    if name in ("analyze", "build_report", "save_report"):
        from . import core

        return getattr(core, name)
    if name == "Config":
        from .config import Config

        return Config
    if name == "Report":
        from .model import Report

        return Report
    raise AttributeError(name)


__all__ = ["Config", "Report", "analyze", "build_report", "save_report", "__version__"]
