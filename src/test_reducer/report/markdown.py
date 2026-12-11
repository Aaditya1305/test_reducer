"""Markdown report, e.g. for a pull-request comment or a CI job summary."""

from __future__ import annotations

from typing import List

from .._term import seconds
from ..model import Report
from . import register
from .console import file_gaps, redundant_sorted, survived_sorted


def _code(text: str) -> str:
    text = " ".join(text.split()).replace("|", "\\|")
    if len(text) > 80:
        text = text[:79] + "…"
    return f"`{text}`" if "`" not in text else text


@register("markdown")
def render_markdown(report: Report, limit: int = 50, **options) -> str:
    s = report.summary
    out: List[str] = []
    add = out.append
    add("## ✂️ test-reducer")
    add("")
    if s.tests_redundant:
        add(f"**{s.tests_passing} → {s.tests_kept} tests (−{s.reduction:.0f}%)** with the same "
            f"mutation score{' and line coverage' if report.settings.get('keep_coverage', True) else ''}.")
    else:
        add("**Every test earns its place.** Nothing to remove.")
    add("")
    add("| | Full suite | Reduced suite |")
    add("|---|---:|---:|")
    add(f"| Tests | {s.tests_passing} | {s.tests_kept} |")
    add(f"| Test time | {seconds(s.duration_full)} | {seconds(s.duration_kept)} |")
    add(f"| Mutation score | {s.mutation_score:.1f}% | {s.mutation_score:.1f}% |")
    add("")
    add(f"Mutants: {s.mutants_total} total, {s.mutants_killed + s.mutants_timeout} killed, "
        f"{s.mutants_survived} survived, {s.mutants_no_coverage} not covered.")
    add("")

    redundant = redundant_sorted(report)
    if redundant:
        add(f"<details><summary><b>Redundant tests ({len(redundant)})</b></summary>")
        add("")
        add("| Test | Why it is redundant |")
        add("|---|---|")
        for t in redundant[: limit or None]:
            add(f"| `{t.nodeid}` | {t.reason} |")
        if limit and len(redundant) > limit:
            add(f"| … | {len(redundant) - limit} more |")
        add("")
        add("</details>")
        add("")

    gaps = file_gaps(report)
    if len(gaps) > 1:  # one file: the mutant list below says it all
        add(f"<details><summary><b>Gaps by file ({len(gaps)})</b>: where undetected mutants are</summary>")
        add("")
        add("| File | Undetected | Survived | Not covered | Score |")
        add("|---|---:|---:|---:|---:|")
        for g in gaps[: limit or None]:
            add(f"| `{g.file}` | {g.undetected} | {g.survived} | {g.no_coverage} | {g.score:.0f}% |")
        if limit and len(gaps) > limit:
            add(f"| … | {len(gaps) - limit} more | | | |")
        add("")
        add("</details>")
        add("")

    survived = survived_sorted(report)
    if survived:
        add(f"<details><summary><b>Surviving mutants ({len(survived)})</b>: bugs no test catches, worst files first</summary>")
        add("")
        add("| Location | Original | Mutant |")
        add("|---|---|---|")
        for m in survived[: limit or None]:
            add(f"| `{m.file}:{m.line}` | {_code(m.original)} | {_code(m.replacement)} |")
        if limit and len(survived) > limit:
            add(f"| … | {len(survived) - limit} more | |")
        add("")
        add("</details>")
        add("")
    for w in report.warnings:
        add(f"> ⚠️ {w}")
    if report.warnings:
        add("")
    return "\n".join(out)
