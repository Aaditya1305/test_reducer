import random

from test_reducer.reduce import reduce_suite


def test_reduction_explains_every_decision():
    reqs = {
        "strong": {1, 2, 3},
        "unique": {4},
        "dup": {1, 2, 3},
        "weak": {1},
        "nothing": set(),
    }
    red = reduce_suite(reqs)
    assert red.kept == ["strong", "unique"]
    assert red.unique == {"strong": 0, "unique": 1}
    assert red.duplicate_of == {"dup": "strong"}
    assert red.covered_by["weak"] == ["strong"]
    assert "nothing" in red.removed and "nothing" not in red.covered_by
    assert red.duplicates == [["strong", "dup"]]


def test_optimize_time_prefers_fast_tests():
    reqs = {"slow_all": {1, 2}, "fast_a": {1}, "fast_b": {2}}
    cost = {"slow_all": 10.0, "fast_a": 0.1, "fast_b": 0.1}
    assert reduce_suite(reqs, cost, optimize="count").kept == ["slow_all"]
    assert reduce_suite(reqs, cost, optimize="time").kept == ["fast_a", "fast_b"]


def test_random_suites_keep_everything_with_no_removable_test():
    rng = random.Random(7)
    for _ in range(200):
        reqs = {f"t{i}": set(rng.sample(range(30), rng.randint(0, 8))) for i in range(rng.randint(1, 25))}
        red = reduce_suite(reqs)
        full = set().union(*reqs.values())
        kept_union = set().union(*(reqs[t] for t in red.kept)) if red.kept else set()
        assert kept_union == full
        for t in red.kept:  # minimality: no kept test can be dropped
            others = set().union(*(reqs[o] for o in red.kept if o != t)) if len(red.kept) > 1 else set()
            assert not reqs[t] <= others
