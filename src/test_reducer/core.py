"""The analysis pipeline.

    baseline run ──► mutants ──► kill matrix ──► minimal suite ──► Report
    (outcome,        (AST ops,    (only tests      (set cover over
     duration,        per file)    covering the     killed mutants
     coverage)                     mutated line)    + covered lines)
"""

from __future__ import annotations

import importlib
import os
import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Set, Tuple

from . import __version__
from .config import Config
from .model import (
    ERROR, FAILING, KEPT, KILLED, NO_COVERAGE, REDUNDANT, SURVIVED, TIMEOUT,
    Mutant, Report, Summary, TestResult, short_nodeid,
)
from .mutation import SourceModule, get_operators
from .reduce import reduce_suite, requirement_sets
from .runner.pytest_runner import PytestRunner, default_python

Progress = Callable[..., None]


class AnalysisError(RuntimeError):
    pass


def _noop(event: str, **data) -> None:
    pass


def _rel(path: str, root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return Path(path).as_posix()


def analyze(config: Config, progress: Optional[Progress] = None) -> Report:
    """Run the full analysis and return a :class:`Report` (not yet saved)."""
    progress = progress or _noop
    started = time.monotonic()
    root = config.root
    for plugin in config.plugins:
        importlib.import_module(plugin)
    operators = get_operators(config.operators or None)
    files = config.source_files()
    if not files:
        raise AnalysisError("no Python source files found to mutate")
    python = config.python or default_python(root)
    runner = PytestRunner(root, python, config.pytest_args, config.tests,
                          operators=config.operators or None, plugins=config.plugins)
    warnings: List[str] = []
    try:
        runner.probe()

        # 1. Baseline -------------------------------------------------------
        progress("baseline", python=python, files=len(files))
        base = runner.run(targets=[str(f) for f in files])
        tests: Dict[str, TestResult] = {}
        test_paths: Dict[str, str] = {}
        for nodeid, ev in base.results.items():
            lines = {_rel(p, root): ls for p, ls in (ev.get("lines") or {}).items()}
            tests[nodeid] = TestResult(
                nodeid=nodeid, file=_rel(ev["path"], root), outcome=ev["outcome"],
                duration=round(ev.get("duration", 0.0), 6), lines=lines,
            )
            test_paths[nodeid] = ev["path"]
        if not tests:
            raise AnalysisError("pytest collected no tests.\n\n" + base.output.strip()[-3000:])
        passing = [t for t in tests.values() if t.passed]
        if not passing:
            raise AnalysisError("no test passes without mutations.\n\n" + base.output.strip()[-3000:])
        failing = [t for t in tests.values() if not t.passed]
        if failing:
            warnings.append(f"{len(failing)} test(s) failed or were skipped in the baseline run; they are left untouched")
        if base.collect_errors:
            warnings.append(f"{len(base.collect_errors)} collection error(s) in the baseline run")
        if not any(t.lines for t in passing) and not base.global_lines:
            warnings.append(
                "tests never executed the source files being mutated. If your package is installed "
                "into site-packages, reinstall it in editable mode (`pip install -e .`) or set --source."
            )
        progress("baseline_done", tests=len(tests), passing=len(passing), wall=base.wall)

        # 2. Mutants --------------------------------------------------------
        order = {t.nodeid: i for i, t in enumerate(passing)}
        line_tests: Dict[Tuple[str, int], Set[str]] = {}
        for t in passing:
            for f, ls in t.lines.items():
                for ln in ls:
                    line_tests.setdefault((f, ln), set()).add(t.nodeid)
        global_lines = {(_rel(p, root), ln) for p, ls in base.global_lines.items() for ln in ls}
        all_passing = [t.nodeid for t in passing]

        mutants: List[Mutant] = []
        abs_path: Dict[str, str] = {}
        for f in files:
            rel = _rel(str(f), root)
            abs_path[rel] = str(f)
            try:
                module = SourceModule(str(f), operators=operators)
            except (SyntaxError, UnicodeDecodeError) as exc:
                warnings.append(f"skipped {rel}: {exc}")
                continue
            for p in module.points:
                m = Mutant(
                    id=f"{rel}:{p.index}", file=rel, index=p.index, line=p.line, col=p.col,
                    operator=p.operator, description=p.description,
                    original=p.original, replacement=p.replacement, lines=list(p.lines),
                )
                if any((rel, ln) in global_lines for ln in p.lines):
                    m.covered_by = list(all_passing)
                else:
                    covering: Set[str] = set()
                    for ln in p.lines:
                        covering |= line_tests.get((rel, ln), set())
                    m.covered_by = sorted(covering, key=order.__getitem__)
                if not m.covered_by:
                    m.status = NO_COVERAGE
                mutants.append(m)

        todo = [m for m in mutants if not m.status]
        if config.max_mutants and len(todo) > config.max_mutants:
            rng = random.Random(config.seed)
            sample = {m.id for m in rng.sample(todo, config.max_mutants)}
            dropped = len(todo) - len(sample)
            mutants = [m for m in mutants if m.status or m.id in sample]
            todo = [m for m in todo if m.id in sample]
            warnings.append(f"sampled {len(todo)} of {len(todo) + dropped} covered mutants (--max-mutants)")

        # 3. Kill matrix ----------------------------------------------------
        durations = {t.nodeid: t.duration for t in passing}
        overhead = max(0.5, base.wall - sum(t.duration for t in tests.values()))
        progress("mutants", total=len(mutants), todo=len(todo), jobs=config.jobs)

        def run_one(m: Mutant):
            budget = sum(durations[t] for t in m.covered_by)
            timeout = 2 * overhead + config.timeout_grace + config.timeout_factor * budget
            return runner.run_mutant(abs_path[m.file], m.index, m.covered_by, test_paths, timeout)

        done = 0
        with ThreadPoolExecutor(max_workers=config.jobs) as pool:
            futures = {pool.submit(run_one, m): m for m in todo}
            try:
                for fut in as_completed(futures):
                    m = futures[fut]
                    out = fut.result()
                    if out.invalid or out.error:
                        m.status = ERROR
                    elif out.killers or out.crashed:
                        m.status = KILLED
                    elif out.timed_out:
                        m.status = TIMEOUT
                    else:
                        m.status = SURVIVED
                    m.killers = sorted(set(out.killers) | set(out.timed_out) | set(out.crashed),
                                       key=order.__getitem__)
                    m.crashed = list(out.crashed)
                    m.detail = out.status_detail
                    done += 1
                    progress("mutant_done", mutant=m, done=done, todo=len(todo))
            except KeyboardInterrupt:
                for f in futures:
                    f.cancel()
                raise
    finally:
        runner.cleanup()

    # 4. Reduce -------------------------------------------------------------
    report = build_report(config, tests, mutants, warnings, python)
    report.summary.elapsed = round(time.monotonic() - started, 2)
    progress("done", report=report)
    return report


def build_report(config: Config, tests: Dict[str, TestResult], mutants: List[Mutant],
                 warnings: List[str], python: str = "") -> Report:
    """Turn a kill matrix into a reduced suite with explanations."""
    root = config.root
    passing = [t for t in tests.values() if t.passed]
    kills: Dict[str, List[str]] = {t.nodeid: [] for t in passing}
    sole_killer: Dict[str, int] = {}
    crash_only: List[Mutant] = []
    for m in mutants:
        if m.status in (KILLED, TIMEOUT):
            # Failing because the module no longer imports says nothing about a test.
            credited = [k for k in m.killers if k not in m.crashed]
            if not credited:
                crash_only.append(m)
            for k in credited:
                if k in kills:
                    kills[k].append(m.id)
            if len(credited) == 1:
                sole_killer[credited[0]] = sole_killer.get(credited[0], 0) + 1
    lines = {t.nodeid: [f"{f}:{ln}" for f, ls in t.lines.items() for ln in ls] for t in passing}
    line_owner: Dict[str, List[str]] = {}
    for t, ls in lines.items():
        for ln in ls:
            line_owner.setdefault(ln, []).append(t)
    reqs = requirement_sets(kills, lines if config.keep_coverage else None)
    for m in crash_only:  # still must be caught by the reduced suite, by any of them
        for k in m.killers:
            if k in reqs:
                reqs[k].add(("m", m.id))
    red = reduce_suite(reqs, {t.nodeid: t.duration for t in passing},
                       optimize=config.optimize, strategy=config.strategy)

    for t in tests.values():
        t.kills = kills.get(t.nodeid, [])
        if not t.passed:
            t.status, t.reason = FAILING, f"{t.outcome} in baseline run; not analysed"
    for nodeid in red.kept:
        t = tests[nodeid]
        t.status = KEPT
        sole = sole_killer.get(nodeid, 0)
        only_lines = sum(1 for ln in lines[nodeid] if len(line_owner[ln]) == 1)
        if sole:
            t.reason = f"only test that kills {sole} mutant{'s' if sole != 1 else ''}"
        elif config.keep_coverage and only_lines:
            t.reason = f"only test that runs {only_lines} line{'s' if only_lines != 1 else ''}"
        else:
            t.reason = f"kills {len(t.kills)} mutant{'s' if len(t.kills) != 1 else ''}; needed for the minimal set"
    for nodeid in red.removed:
        t = tests[nodeid]
        t.status = REDUNDANT
        t.covered_by = red.covered_by.get(nodeid, [])
        t.duplicate_of = red.duplicate_of.get(nodeid)
        if not t.lines and not t.kills:
            t.reason = "never executes the code under test"
        elif not t.kills:
            t.reason = "kills 0 mutants: assertions are missing or too weak"
        elif t.duplicate_of:
            t.reason = f"duplicate of {short_nodeid(t.duplicate_of, nodeid)}"
        else:
            t.reason = "subsumed by " + ", ".join(short_nodeid(c, nodeid) for c in t.covered_by)

    s = Summary()
    s.tests_total = len(tests)
    s.tests_passing = len(passing)
    s.tests_kept = len(red.kept)
    s.tests_redundant = len(red.removed)
    s.mutants_total = len(mutants)
    for m in mutants:
        if m.status == KILLED:
            s.mutants_killed += 1
        elif m.status == SURVIVED:
            s.mutants_survived += 1
        elif m.status == NO_COVERAGE:
            s.mutants_no_coverage += 1
        elif m.status == TIMEOUT:
            s.mutants_timeout += 1
        elif m.status == ERROR:
            s.mutants_error += 1
    s.duration_full = round(sum(t.duration for t in passing), 4)
    s.duration_kept = round(sum(tests[t].duration for t in red.kept), 4)

    return Report(
        root=str(root),
        sources=sorted({m.file for m in mutants}) or config.source_roots(),
        tests=tests,
        mutants=mutants,
        summary=s,
        duplicates=red.duplicates,
        settings={
            "operators": config.operators or [op.name for op in get_operators()],
            "keep_coverage": config.keep_coverage,
            "optimize": config.optimize,
            "strategy": config.strategy,
            "max_mutants": config.max_mutants,
            "python": os.path.relpath(python, root) if python and python.startswith(str(root)) else python,
        },
        warnings=warnings,
        tool_version=__version__,
        created=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )


def save_report(report: Report, config: Config) -> Path:
    out = config.output_path
    out.mkdir(parents=True, exist_ok=True)
    gitignore = out / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text("# created by test-reducer\n*\n", encoding="utf-8")
    report.save(str(config.report_path))
    return config.report_path
