"""Report renderers.

Each renderer is a function ``(report, **options) -> str`` registered under a
format name. Add your own with::

    from test_reducer.report import register

    @register("csv")
    def render_csv(report, **options):
        ...
"""

from __future__ import annotations

from typing import Callable, Dict

from ..model import Report

Renderer = Callable[..., str]
RENDERERS: Dict[str, Renderer] = {}


def register(name: str):
    def deco(fn: Renderer) -> Renderer:
        RENDERERS[name] = fn
        return fn

    return deco


def render(report: Report, fmt: str = "console", **options) -> str:
    try:
        renderer = RENDERERS[fmt]
    except KeyError:
        raise ValueError(f"unknown format {fmt!r}; choose from {', '.join(sorted(RENDERERS))}")
    return renderer(report, **options)


@register("json")
def render_json(report: Report, **options) -> str:
    return report.to_json()


from . import agent, console, markdown  # noqa: E402,F401  (register built-ins)
