"""Empirical complexity: time a function on growing inputs and fit growth curves.

The size schedule adapts. It doubles n while growth looks polynomial and
switches to small additive steps once runtimes explode (exponential code), so a
naive Fibonacci does not hang the grader.
"""
from __future__ import annotations

import gc
import math
import time
from dataclasses import dataclass
from typing import Callable

CLASSES: dict[str, Callable[[float], float]] = {
    "O(1)": lambda n: 1.0,
    "O(log n)": lambda n: math.log2(n + 1),
    "O(n)": lambda n: n,
    "O(n log n)": lambda n: n * math.log2(n + 1),
    "O(n^2)": lambda n: n * n,
    "O(n^3)": lambda n: n ** 3,
}  # exponential growth is fitted separately (see fit_exponential) so its base is not fixed at 2
ORDER = list(CLASSES) + ["O(2^n)"]


@dataclass
class Fit:
    label: str
    error: float      # mean squared relative error; lower is better
    scale: float


def time_once(func, make_input, n: int, min_total: float = 0.004, max_reps: int = 20000) -> float:
    """Seconds per call at size n. Inputs are built before the clock starts."""
    reps = 1
    while True:
        inputs = [make_input(n) for _ in range(reps)]
        gc.disable()
        t0 = time.perf_counter()
        for x in inputs:
            func(x)
        total = time.perf_counter() - t0
        gc.enable()
        if total >= min_total or reps >= max_reps:
            return total / reps
        reps = min(max_reps, reps * 4)


def measure(func, make_input, start: int = 8, budget: float = 0.25, max_n: int = 200_000,
            trials: int = 3) -> list[tuple[int, float]]:
    """Return (n, seconds) pairs, best of `trials` at each size."""
    points: list[tuple[int, float]] = []
    n = start
    additive = False
    while n <= max_n:
        t = min(time_once(func, make_input, n) for _ in range(trials))
        points.append((n, t))
        if t > budget or len(points) >= 14:
            break
        if len(points) >= 2 and not additive:
            (n0, t0), (n1, t1) = points[-2], points[-1]
            if t0 > 0 and t1 / t0 > 20:   # far faster than cubic growth for a doubling
                additive = True
        n = n + max(1, n // 8) if additive else n * 2
    return points


def fit(points: list[tuple[int, float]]) -> list[Fit]:
    """Fit t ~ a + b*g(n) for each class. Rank by relative error."""
    fits = []
    ts = [t for _, t in points]
    for label, g in CLASSES.items():
        try:
            gs = [g(n) for n, _ in points]
        except OverflowError:
            continue
        if any(math.isinf(v) for v in gs):
            continue
        # weighted least squares with weight 1/t^2 (relative error)
        w = [1 / (t * t) for t in ts]
        sw = sum(w); sx = sum(wi * x for wi, x in zip(w, gs)); sy = sum(wi * y for wi, y in zip(w, ts))
        sxx = sum(wi * x * x for wi, x in zip(w, gs)); sxy = sum(wi * x * y for wi, x, y in zip(w, gs, ts))
        den = sw * sxx - sx * sx
        if label == "O(1)" or abs(den) < 1e-300:
            a, b = sy / sw, 0.0
        else:
            b = (sw * sxy - sx * sy) / den
            a = (sy - b * sx) / sw
            if b < 0:  # growth must not be negative; fall back to constant
                a, b = sy / sw, 0.0
        err = sum(((a + b * x) - y) ** 2 / (y * y) for x, y in zip(gs, ts)) / len(ts)
        fits.append(Fit(label, err, b))
    exp = fit_exponential(points)
    if exp:
        fits.append(exp)
    fits.sort(key=lambda f: f.error)
    return fits


def fit_exponential(points) -> Fit | None:
    """Fit log t = a + n log c. Reported as O(2^n) (the exponential family); `scale` holds c."""
    if len(points) < 3:
        return None
    xs = [n for n, _ in points]; ys = [math.log(t) for _, t in points]
    mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
    den = sum((x - mx) ** 2 for x in xs)
    if den == 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / den
    if slope <= 0:
        return None
    a = my - slope * mx
    err = sum((math.exp(a + slope * x) - t) ** 2 / (t * t) for x, (_, t) in zip(xs, points)) / len(xs)
    return Fit("O(2^n)", err, math.exp(slope))


def log_log_slope(points) -> float:
    """Slope of log t vs log n over the larger half: ~1 linear, ~2 quadratic."""
    pts = points[len(points) // 2:] if len(points) >= 4 else points
    xs = [math.log(n) for n, _ in pts]; ys = [math.log(t) for _, t in pts]
    mx = sum(xs) / len(xs); my = sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = sum((x - mx) ** 2 for x in xs) or 1e-12
    return num / den
