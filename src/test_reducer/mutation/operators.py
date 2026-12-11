"""Mutation operators.

An operator looks at a single AST node and yields zero or more *replacement*
nodes, each describing one mutant. Operators are pure: they never modify the
node they are given.

Add your own operator by subclassing :class:`Operator` and decorating it with
:func:`register`::

    from test_reducer.mutation import Operator, register

    @register
    class SwapMinMax(Operator):
        name = "min-max"
        description = "min(...) <-> max(...)"
        node_types = (ast.Call,)

        def mutate(self, node):
            if isinstance(node.func, ast.Name) and node.func.id in ("min", "max"):
                new = copy.copy(node)
                other = "max" if node.func.id == "min" else "min"
                new.func = ast.Name(id=other, ctx=ast.Load())
                yield new, f"{node.func.id} -> {other}"

then list the module under ``plugins`` in ``[tool.test-reducer]``.
"""

from __future__ import annotations

import ast
import copy
from typing import Dict, Iterator, List, Optional, Tuple, Type

Replacement = Tuple[ast.AST, str]


class Operator:
    """Base class for mutation operators."""

    #: Unique, kebab-case identifier (used in config and reports).
    name: str = ""
    #: One-line human description.
    description: str = ""
    #: AST node classes this operator is interested in.
    node_types: Tuple[type, ...] = ()
    #: Whether the operator is enabled when the user does not choose operators.
    default: bool = True

    def mutate(self, node: ast.AST) -> Iterator[Replacement]:  # pragma: no cover
        raise NotImplementedError


OPERATORS: Dict[str, Type[Operator]] = {}


def register(cls: Type[Operator]) -> Type[Operator]:
    """Class decorator registering a mutation operator."""
    if not cls.name:
        raise ValueError(f"{cls.__qualname__} needs a 'name'")
    OPERATORS[cls.name] = cls
    return cls


def get_operators(names: Optional[List[str]] = None) -> List[Operator]:
    """Instantiate operators by name (default: every operator with ``default=True``)."""
    if not names:
        return [cls() for cls in OPERATORS.values() if cls.default]
    unknown = [n for n in names if n not in OPERATORS]
    if unknown:
        raise ValueError(
            f"unknown operator(s): {', '.join(unknown)}; available: {', '.join(OPERATORS)}"
        )
    return [OPERATORS[n]() for n in names]


def _sym(op: ast.AST) -> str:
    return _SYMBOLS.get(type(op), type(op).__name__)


_SYMBOLS = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//",
    ast.Mod: "%", ast.Pow: "**", ast.LShift: "<<", ast.RShift: ">>",
    ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^", ast.MatMult: "@",
    ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==",
    ast.NotEq: "!=", ast.Is: "is", ast.IsNot: "is not", ast.In: "in",
    ast.NotIn: "not in", ast.And: "and", ast.Or: "or",
}


@register
class Arithmetic(Operator):
    name = "arithmetic"
    description = "swap arithmetic/bitwise operators: + <-> -, * <-> /, // -> /, ..."
    node_types = (ast.BinOp, ast.AugAssign)

    SWAPS = {
        ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.Div: ast.Mult,
        ast.FloorDiv: ast.Div, ast.Mod: ast.Mult, ast.Pow: ast.Mult,
        ast.LShift: ast.RShift, ast.RShift: ast.LShift, ast.BitAnd: ast.BitOr,
        ast.BitOr: ast.BitAnd, ast.BitXor: ast.BitAnd,
    }

    def mutate(self, node):
        target = self.SWAPS.get(type(node.op))
        if target is None:
            return
        new = copy.copy(node)
        new.op = target()
        yield new, f"{_sym(node.op)} -> {_sym(new.op)}"


@register
class Comparison(Operator):
    name = "comparison"
    description = "shift boundaries / negate comparisons: < -> <=, == -> !=, in -> not in, ..."
    node_types = (ast.Compare,)

    SWAPS = {
        ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt,
        ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Is: ast.IsNot, ast.IsNot: ast.Is,
        ast.In: ast.NotIn, ast.NotIn: ast.In,
    }

    def mutate(self, node):
        for i, op in enumerate(node.ops):
            target = self.SWAPS.get(type(op))
            if target is None:
                continue
            new = copy.copy(node)
            new.ops = list(node.ops)
            new.ops[i] = target()
            yield new, f"{_sym(op)} -> {_sym(new.ops[i])}"


@register
class Boolean(Operator):
    name = "boolean"
    description = "and <-> or, drop `not`"
    node_types = (ast.BoolOp, ast.UnaryOp)

    def mutate(self, node):
        if isinstance(node, ast.BoolOp):
            new = copy.copy(node)
            new.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
            yield new, f"{_sym(node.op)} -> {_sym(new.op)}"
        elif isinstance(node.op, ast.Not):
            yield node.operand, "drop `not`"


@register
class Unary(Operator):
    name = "unary"
    description = "drop unary minus / bitwise invert: -x -> x"
    node_types = (ast.UnaryOp,)

    def mutate(self, node):
        if isinstance(node.op, (ast.USub, ast.Invert)) and not isinstance(node.operand, ast.Constant):
            yield node.operand, f"drop unary `{'-' if isinstance(node.op, ast.USub) else '~'}`"


@register
class Constant(Operator):
    name = "constant"
    description = "change literals: True <-> False, n -> n + 1, 'text' -> ''"
    node_types = (ast.Constant,)

    def mutate(self, node):
        value = node.value
        if isinstance(value, bool):
            new_value = not value
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            new_value = value + 1
        elif isinstance(value, str):
            new_value = "" if value else "XX"
        else:
            return
        yield ast.Constant(value=new_value), f"{value!r} -> {new_value!r}"


@register
class Condition(Operator):
    name = "condition"
    description = "negate non-comparison conditions: if x: -> if not x:"
    node_types = (ast.If, ast.While, ast.IfExp)

    def mutate(self, node):
        if isinstance(node.test, (ast.Compare, ast.BoolOp, ast.Constant)):
            return  # covered by the comparison/boolean/constant operators
        if isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not):
            return  # covered by the boolean operator
        new = copy.copy(node)
        new.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
        yield new, "negate condition"


@register
class ReturnValue(Operator):
    name = "return"
    description = "return <expr> -> return None"
    node_types = (ast.Return,)

    def mutate(self, node):
        if node.value is None:
            return
        if isinstance(node.value, ast.Constant) and node.value.value is None:
            return
        yield ast.Return(value=ast.Constant(value=None)), "return None"


@register
class RemoveStatement(Operator):
    name = "statement"
    description = "remove a call statement or `raise` (replace with `pass`)"
    node_types = (ast.Expr, ast.Raise)

    def mutate(self, node):
        if isinstance(node, ast.Expr):
            if not isinstance(node.value, ast.Call):
                return
            yield ast.Pass(), "remove call"
        else:
            yield ast.Pass(), "remove raise"


@register
class LoopControl(Operator):
    name = "loop-control"
    description = "break <-> continue"
    node_types = (ast.Break, ast.Continue)

    def mutate(self, node):
        if isinstance(node, ast.Break):
            yield ast.Continue(), "break -> continue"
        else:
            yield ast.Break(), "continue -> break"
