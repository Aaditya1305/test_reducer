"""Pick the smallest set of tests that preserves what the suite can detect.

This is a weighted *set cover* problem: every test "covers" the mutants it
kills (and, optionally, the source lines it executes); we want the fewest (or
fastest) tests whose union still covers everything the full suite covers.

Strategies are registered in :data:`STRATEGIES` so better solvers (ILP,
history-aware, flaky-aware...) can be plugged in without touching callers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, Hashable, Iterable, List, Mapping, Optional, Set


@dataclass
class Reduction:
    kept: List[str]
    removed: List[str]
    #: kept test -> number of requirements nobody else satisfies
    unique: Dict[str, int] = field(default_factory=dict)
    #: removed test -> kept tests that together subsume it
    covered_by: Dict[str, List[str]] = field(default_factory=dict)
    #: removed test -> kept test with the identical requirement set
    duplicate_of: Dict[str, str] = field(default_factory=dict)
    #: groups of tests with identical (non-empty) requirement sets
    duplicates: List[List[str]] = field(default_factory=list)


def _popcount(x: int) -> int:
    return bin(x).count("1")


class Problem:
    """Requirements encoded as integer bitsets for fast unions/intersections."""

    def __init__(self, requirements: Mapping[str, Iterable[Hashable]], cost: Mapping[str, float]):
        self.tests = list(requirements)
        index: Dict[Hashable, int] = {}
        self.bits: Dict[str, int] = {}
        for t in self.tests:
            b = 0
            for r in requirements[t]:
                b |= 1 << index.setdefault(r, len(index))
            self.bits[t] = b
        self.universe = 0
        for b in self.bits.values():
            self.universe |= b
        self.cost = {t: float(cost.get(t, 0.0)) for t in self.tests}
        #: cost rounded to 10ms so timing noise never decides between equal tests
        self.rank = {t: round(c, 2) for t, c in self.cost.items()}
        self.order = {t: i for i, t in enumerate(self.tests)}

    def unique_bits(self) -> int:
        """Requirements satisfied by exactly one test."""
        once = twice = 0
        for b in self.bits.values():
            twice |= once & b
            once |= b
        return once & ~twice


def greedy(problem: Problem, optimize: str = "count", required: Iterable[str] = ()) -> List[str]:
    """Required and essential tests first, then greedy set cover, then drop leftovers."""
    bits, cost, rank, order = problem.bits, problem.cost, problem.rank, problem.order
    required = set(required)
    # 1. Pinned tests, and tests that are the only ones satisfying some requirement.
    unique_bits = problem.unique_bits()
    kept = [t for t in problem.tests if t in required or bits[t] & unique_bits]
    covered = 0
    for t in kept:
        covered |= bits[t]
    # 2. Greedy: repeatedly take the test adding the most (per second, if timing).
    remaining = problem.universe & ~covered
    mandatory = set(kept)
    candidates = [t for t in problem.tests if t not in mandatory and bits[t]]
    while remaining:
        def score(t: str):
            gain = _popcount(bits[t] & remaining)
            if optimize == "time":
                return (gain / (cost[t] + 1e-3), gain, -order[t])
            return (gain, -rank[t], -order[t])

        best = max(candidates, key=score)
        if not bits[best] & remaining:  # pragma: no cover - cannot happen
            break
        kept.append(best)
        candidates.remove(best)
        remaining &= ~bits[best]
    # 3. Reverse elimination: drop kept tests whose work others already do.
    for t in sorted(kept, key=lambda t: (-rank[t], -order[t])):
        if t in required:
            continue
        others = 0
        for o in kept:
            if o != t:
                others |= bits[o]
        if bits[t] & ~others == 0:
            kept.remove(t)
    return sorted(kept, key=order.__getitem__)


STRATEGIES: Dict[str, Callable[..., List[str]]] = {"greedy": greedy}


def reduce_suite(
    requirements: Mapping[str, Iterable[Hashable]],
    cost: Optional[Mapping[str, float]] = None,
    optimize: str = "count",
    strategy: str = "greedy",
    required: Iterable[str] = (),
) -> Reduction:
    """Compute a minimal suite and explain every decision.

    ``requirements`` maps each test to what it contributes (e.g. killed mutant
    ids, covered lines). The result keeps the union of requirements intact.
    """
    problem = Problem(requirements, cost or {})
    kept = STRATEGIES[strategy](problem, optimize=optimize, required=required)
    kept_set = set(kept)
    bits = problem.bits

    # Uniqueness of kept tests (w.r.t. the whole suite, i.e. "irreplaceable").
    unique_bits = problem.unique_bits()
    unique = {t: _popcount(bits[t] & unique_bits) for t in kept}

    # Duplicate groups (identical, non-empty requirement sets).
    groups: Dict[int, List[str]] = {}
    for t in problem.tests:
        if bits[t]:
            groups.setdefault(bits[t], []).append(t)
    duplicates = [g for g in groups.values() if len(g) > 1]

    red = Reduction(kept=kept, removed=[t for t in problem.tests if t not in kept_set],
                    unique=unique, duplicates=duplicates)
    for t in red.removed:
        b = bits[t]
        if not b:
            continue
        twin = next((k for k in groups.get(b, []) if k in kept_set), None)
        if twin is not None:
            red.duplicate_of[t] = twin
            red.covered_by[t] = [twin]
            continue
        # Small explanation: greedy cover of this test's requirements by kept tests.
        need, chosen = b, []
        while need:
            best = max(kept, key=lambda k: (_popcount(bits[k] & need), -problem.order[k]))
            chosen.append(best)
            need &= ~bits[best]
        red.covered_by[t] = chosen
    return red


def requirement_sets(
    kills: Mapping[str, Iterable[str]],
    lines: Optional[Mapping[str, Iterable[str]]] = None,
) -> Dict[str, Set[Hashable]]:
    """Combine killed mutants and (optionally) covered lines into requirements."""
    out: Dict[str, Set[Hashable]] = {}
    for t, ms in kills.items():
        out[t] = {("m", m) for m in ms}
    if lines is not None:
        for t, ls in lines.items():
            out.setdefault(t, set()).update(("l", line) for line in ls)
    return out
