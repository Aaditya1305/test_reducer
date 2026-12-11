"""Human-friendly terminal report."""

from __future__ import annotations

from typing import List

from .._term import Style, plural, seconds, truncate, width
from ..model import Mutant, Report, TestResult, short_nodeid
from . import register


def redundant_sorted(report: Report) -> List[TestResult]:
    """Most actionable first: tests that check nothing, then duplicates, then subsumed."""

    def key(t: TestResult):
        if not t.kills:
            rank = 0
        elif t.duplicate_of:
            rank = 1
        else:
            rank = 2
        return (rank, t.file, t.nodeid)

    return sorted(report.redundant, key=key)


def mutant_label(m: Mutant, limit: int = 60) -> str:
    old = truncate(m.original, limit // 2)
    new = truncate(m.replacement, limit // 2)
    return f"{old}  →  {new}"


@register("console")
def render_console(report: Report, color: bool = False, limit: int = 15, **options) -> str:
    st = Style(color)
    s = report.summary
    w = width()
    out: List[str] = []
    add = out.append

    add("")
    add(st(" test-reducer", "bold") + st(f" {report.tool_version}", "dim"))
    add("")
    failing = s.tests_total - s.tests_passing
    suite = f"{plural(s.tests_total, 'test')}"
    if failing:
        suite += st(f" ({failing} failing/skipped, ignored)", "yellow")
    add(f"  {st('Suite', 'bold'):<20} {suite} · {seconds(s.duration_full)}")
    parts = [f"{s.mutants_total} mutants", st(f"{s.mutants_killed + s.mutants_timeout} killed", "green")]
    if s.mutants_survived:
        parts.append(st(f"{s.mutants_survived} survived", "red"))
    if s.mutants_no_coverage:
        parts.append(st(f"{s.mutants_no_coverage} not covered", "yellow"))
    if s.mutants_error:
        parts.append(st(f"{s.mutants_error} errors", "gray"))
    add(f"  {st('Mutants', 'bold'):<20} " + " · ".join(parts))
    score_color = "green" if s.mutation_score >= 80 else "yellow" if s.mutation_score >= 60 else "red"
    add(f"  {st('Score', 'bold'):<20} " + st(f"{s.mutation_score:.1f}%", score_color, "bold") + " mutation score")
    add(f"  {st('Scope', 'bold'):<20} " + st(_scope(report), "dim"))
    add("")

    since = report.settings.get("since")
    candidates = [t for t in report.tests.values() if t.candidate and t.passed]
    if s.tests_redundant and since:
        add("  " + st("✂  ", "magenta")
            + st(f"{s.tests_redundant} of {plural(len(candidates), 'test')} changed since {since}", "bold")
            + st(" add nothing", "magenta", "bold")
            + st("   the existing suite already catches every bug they catch", "dim"))
    elif s.tests_redundant:
        guarantees = "same mutation score" + (", same line coverage" if report.settings.get("keep_coverage", True) else "")
        add("  " + st("✂  ", "magenta") + st(f"{s.tests_passing} → {s.tests_kept} tests", "bold")
            + st(f"  (−{s.reduction:.0f}%)", "magenta", "bold") + st(f"   {guarantees}", "dim"))
        if s.duration_full:
            add(st(f"     {seconds(s.duration_full)} → {seconds(s.duration_kept)} test time", "dim"))
    elif since:
        add("  " + st(f"✓  All {plural(len(candidates), 'test')} changed since {since} earn their place.", "green", "bold"))
    else:
        add("  " + st("✓  Every test earns its place — nothing to remove.", "green", "bold"))
    add("")

    kept = sorted(report.kept, key=lambda t: (t.file, t.nodeid))
    if kept:
        add(st(f"  KEPT ({len(kept)})", "bold", "green") + st("  the tests that catch bugs", "dim"))
        _test_list(out, st, kept, limit, "✓", "green", w, lambda t: t.reason)
        if limit and len(kept) > limit:
            add(st(f"    … {len(kept) - limit} more", "dim"))
        add("")

    redundant = redundant_sorted(report)
    if redundant:
        add(st(f"  REDUNDANT ({len(redundant)})", "bold", "magenta") + st("  safe to delete", "dim"))

        _test_list(out, st, redundant, limit, "✗", "magenta", w, lambda t: t.reason)
        if limit and len(redundant) > limit:
            add(st(f"    … {len(redundant) - limit} more (test-reducer report --all)", "dim"))
        add("")

    survived = sorted(report.survived, key=lambda m: (m.file, m.line, m.col))
    if survived:
        add(st(f"  SURVIVING MUTANTS ({len(survived)})", "bold", "red") + st("  bugs no test catches", "dim"))
        loc_w = min(40, max(len(f"{m.file}:{m.line}") for m in survived) + 2)
        for m in survived[: limit if limit else None]:
            loc = f"{m.file}:{m.line}"
            pad = " " * max(1, loc_w - len(loc))
            add(f"    {st(loc, 'cyan')}{pad}{mutant_label(m, max(30, w - loc_w - 8))}")
        if limit and len(survived) > limit:
            add(st(f"    … {len(survived) - limit} more", "dim"))
        add("")

    for warning in report.warnings:
        add(st(f"  ! {warning}", "yellow"))
    if report.warnings:
        add("")

    steps = []
    if s.tests_redundant:
        steps.append(("test-reducer prune", f"preview deleting {plural(s.tests_redundant, 'redundant test')}"))
        steps.append(("test-reducer prune --write", "delete them"))
        steps.append(("pytest --reduced", f"run only the {s.tests_kept} kept tests"))
    if s.mutants_survived:
        steps.append(("test-reducer report -f agent", f"prompt for your coding agent to close {plural(s.mutants_survived, 'gap')}"))
    if steps:
        add(st("  Next", "bold"))
        for cmd, what in steps:
            add(f"    {st(cmd, 'cyan'):<{38 if not color else 47}} {st(what, 'dim')}")
        add("")
    return "\n".join(out)


def _scope(report: Report) -> str:
    """What the verdicts are measured against: they hold for this code, not forever."""
    st = report.settings
    parts = [f"commit {st['commit']}" if st.get("commit") else "working tree"]
    ops = st.get("operators") or []
    if ops:
        parts.append(plural(len(ops), "operator"))
    if st.get("since"):
        parts.append(f"tests changed since {st['since']}")
    s = report.summary
    if s.mutants_verified:
        check = f"verified on {plural(s.mutants_verified, 'mutant')}"
        if s.unstable_cells:
            check += f" ({s.unstable_cells} unstable kills dropped)"
        parts.append(check)
    return " · ".join(parts)


def _test_list(out, st, tests, limit, mark, color, w, describe) -> None:
    """Tests grouped under their file, names without the file prefix."""
    shown = tests[: limit or None]
    names = {t.nodeid: short_nodeid(t.nodeid, t.nodeid) for t in shown}
    name_w = min(56, max(len(n) for n in names.values()) + 2)
    by_file = {}
    for t in shown:
        by_file.setdefault(t.file, []).append(t)
    for file, group in by_file.items():
        out.append(st(f"    {file}", "dim"))
        for t in group:
            name = truncate(names[t.nodeid], name_w - 2)
            out.append(f"      {st(mark, color)} {name:<{name_w}}" + st(truncate(describe(t), max(20, w - name_w - 10)), "dim"))
