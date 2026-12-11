import textwrap

import pytest

from test_reducer.mutation import SourceModule, get_operators


def mutants(source, operators=None):
    module = SourceModule("m.py", textwrap.dedent(source), get_operators(operators))
    return [(p.operator, p.original, p.replacement) for p in module.points]


@pytest.mark.parametrize(
    "source, operator, expected",
    [
        ("x = a + b", "arithmetic", ("a + b", "a - b")),
        ("x += 1", "arithmetic", ("x += 1", "x -= 1")),
        ("x = a < b", "comparison", ("a < b", "a <= b")),
        ("x = a == b", "comparison", ("a == b", "a != b")),
        ("x = a in b", "comparison", ("a in b", "a not in b")),
        ("x = a and b", "boolean", ("a and b", "a or b")),
        ("x = not a", "boolean", ("not a", "a")),
        ("x = -a", "unary", ("-a", "a")),
        ("x = True", "constant", ("True", "False")),
        ("x = 41", "constant", ("41", "42")),
        ("x = 'hi'", "constant", ("'hi'", "''")),
        ("if ready:\n    go()", "condition", ("ready", "not ready")),
        ("def f():\n    return 1", "return", ("return 1", "return None")),
        ("log()", "statement", ("log()", "pass")),
        ("for i in x:\n    break", "loop-control", ("break", "continue")),
    ],
)
def test_operators(source, operator, expected):
    assert (operator, *expected) in mutants(source, [operator])


def test_skips_code_that_should_not_be_mutated():
    source = '''
    """Module docstring."""
    from typing import TYPE_CHECKING
    __version__ = "1.0"
    if TYPE_CHECKING:
        x = 1 + 1
    def f(a: int = 2) -> str:
        """Docstring."""
        return f"value {a}"
    y = 1 + 1  # pragma: no mutate
    def g():  # pragma: no mutate
        return 3 - 1
    if __name__ == "__main__":
        print(4 + 4)
    '''
    found = mutants(source)
    # Only the default argument (2 -> 3) and the f-string return survive the filters.
    assert sorted(op for op, _, _ in found) == ["constant", "return"]


def test_mutated_code_changes_behaviour_and_leaves_tree_intact():
    module = SourceModule("m.py", "def f(a, b):\n    return a + b\n")
    index = next(p.index for p in module.points if p.operator == "arithmetic")
    namespace = {}
    exec(module.mutated_code(index), namespace)
    assert namespace["f"](5, 3) == 2  # + became -
    exec(compile(module.tree, "m.py", "exec"), namespace)
    assert namespace["f"](5, 3) == 8  # original restored
