"""Static (AST) hints about a function's time complexity.

This never runs the code. It looks at the shape of the source: how deeply loops
nest, whether the function calls itself, how many times, and whether it shrinks
its input by halving. These hints are combined with timing data in grade.py.
"""
from __future__ import annotations

import ast
import inspect
import textwrap
from dataclasses import dataclass, field


@dataclass
class StaticReport:
    name: str
    max_loop_depth: int = 0
    recursive: bool = False
    recursive_calls: int = 0          # most self-calls seen in one body path
    halves_input: bool = False        # n // 2, mid, lo/hi patterns
    uses_sort: bool = False           # sorted(...) or .sort()
    notes: list[str] = field(default_factory=list)

    def guess(self) -> str | None:
        """A coarse guess, or None when the source alone is not enough."""
        if self.recursive:
            if self.recursive_calls >= 2 and not self.halves_input:
                return "O(2^n)"
            if self.recursive_calls >= 2 and self.halves_input:
                return "O(n log n)"
            if self.halves_input:
                return "O(log n)"
            return "O(n)"
        if self.max_loop_depth == 0:
            return "O(n log n)" if self.uses_sort else None
        if self.halves_input and self.max_loop_depth == 1:
            return "O(log n)"
        base = {1: "O(n)", 2: "O(n^2)", 3: "O(n^3)"}.get(self.max_loop_depth)
        if self.uses_sort and self.max_loop_depth == 1:
            return "O(n log n)"
        return base


class _Visitor(ast.NodeVisitor):
    def __init__(self, fname: str):
        self.fname = fname
        self.depth = 0
        self.max_depth = 0
        self.self_calls = 0
        self.halves = False
        self.sort = False

    def _loop(self, node):
        self.depth += 1
        self.max_depth = max(self.max_depth, self.depth)
        self.generic_visit(node)
        self.depth -= 1

    visit_For = visit_While = visit_AsyncFor = _loop

    def visit_comprehension(self, node):
        # each `for` inside a comprehension is one loop level
        self.generic_visit(node)

    def _comp(self, node):
        n = len(node.generators)
        self.depth += n
        self.max_depth = max(self.max_depth, self.depth)
        self.generic_visit(node)
        self.depth -= n

    visit_ListComp = visit_SetComp = visit_DictComp = visit_GeneratorExp = _comp

    def visit_Call(self, node):
        f = node.func
        if isinstance(f, ast.Name) and f.id == self.fname:
            self.self_calls += 1
        if isinstance(f, ast.Name) and f.id == "sorted":
            self.sort = True
        if isinstance(f, ast.Attribute) and f.attr == "sort":
            self.sort = True
        self.generic_visit(node)

    def visit_BinOp(self, node):
        if isinstance(node.op, ast.FloorDiv) and isinstance(node.right, ast.Constant) and node.right.value == 2:
            self.halves = True
        if isinstance(node.op, ast.RShift) and isinstance(node.right, ast.Constant) and node.right.value == 1:
            self.halves = True
        self.generic_visit(node)

    def visit_AugAssign(self, node):
        if isinstance(node.op, (ast.FloorDiv, ast.RShift)) and isinstance(node.value, ast.Constant) and node.value.value in (1, 2):
            self.halves = True
        self.generic_visit(node)


def analyze(func) -> StaticReport:
    src = textwrap.dedent(inspect.getsource(func))
    tree = ast.parse(src)
    fdef = next(n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    v = _Visitor(fdef.name)
    for stmt in fdef.body:
        v.visit(stmt)
    r = StaticReport(
        name=fdef.name,
        max_loop_depth=v.max_depth,
        recursive=v.self_calls > 0,
        recursive_calls=v.self_calls,
        halves_input=v.halves,
        uses_sort=v.sort,
    )
    if r.recursive:
        r.notes.append(f"calls itself {r.recursive_calls} time(s) in its body")
    if r.max_loop_depth:
        r.notes.append(f"loops nest {r.max_loop_depth} deep")
    if r.halves_input:
        r.notes.append("halves a value (n // 2 or >> 1), a log-n signal")
    if r.uses_sort:
        r.notes.append("calls a sort, at least O(n log n)")
    return r
