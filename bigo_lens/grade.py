"""Combine static hints and timing fits into one verdict, then grade it."""
from __future__ import annotations

import json
import urllib.request
from dataclasses import dataclass, asdict

from . import empirical, static

TIE_RATIO = 1.5   # a static guess wins if its timing error is within this factor of the best fit


@dataclass
class Verdict:
    function: str
    verdict: str
    empirical_best: str
    static_guess: str | None
    expected: str | None
    passed: bool | None
    slope: float
    points: list
    ranking: list
    notes: list
    explanation: str | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), indent=2)


def analyze(func, make_input, expected: str | None = None, budget: float = 0.25,
            start: int = 8, max_n: int = 200_000) -> Verdict:
    srep = static.analyze(func)
    points = empirical.measure(func, make_input, start=start, budget=budget, max_n=max_n)
    fits = empirical.fit(points)
    best = fits[0]
    errors = {f.label: f.error for f in fits}
    verdict = best.label
    guess = srep.guess()
    notes = list(srep.notes)
    if guess and guess != best.label and guess in errors:
        if errors[guess] <= max(best.error * TIE_RATIO, best.error + 0.01):
            verdict = guess
            notes.append(f"timing alone preferred {best.label}, but {guess} fits nearly as well "
                         f"and matches the code's structure")
        else:
            notes.append(f"code structure suggests {guess}, but timings clearly say {best.label}")
    exp = next((f for f in fits if f.label == "O(2^n)"), None)
    if verdict == "O(2^n)" and exp:
        notes.append(f"runtime multiplies by about {exp.scale:.2f} each time n grows by 1")
    passed = None
    if expected:
        if expected not in empirical.ORDER:
            raise ValueError(f"expected must be one of {empirical.ORDER}")
        passed = empirical.ORDER.index(verdict) <= empirical.ORDER.index(expected)
    return Verdict(
        function=srep.name, verdict=verdict, empirical_best=best.label, static_guess=guess,
        expected=expected, passed=passed, slope=round(empirical.log_log_slope(points), 3),
        points=[(n, round(t, 9)) for n, t in points],
        ranking=[(f.label, round(f.error, 5)) for f in fits[:4]], notes=notes,
    )


def feedback(v: Verdict) -> str:
    lines = [f"{v.function}: measured {v.verdict}"]
    if v.expected:
        mark = "PASS" if v.passed else "NEEDS WORK"
        lines[0] += f" (target {v.expected}) -> {mark}"
    lines.append(f"  log-log slope {v.slope}  |  fits: " + ", ".join(f"{l} {e}" for l, e in v.ranking))
    lines += [f"  - {n}" for n in v.notes]
    if v.explanation:
        lines.append("  tutor: " + v.explanation.strip().replace("\n", "\n         "))
    return "\n".join(lines)


def explain_with_llm(v: Verdict, source: str, model: str = "llama3.1:8b",
                     host: str = "http://localhost:11434", timeout: float = 120) -> str | None:
    """Ask a local Ollama model for a short hint. The verdict itself never comes from the LLM."""
    prompt = (
        "You are a teaching assistant for a data structures course. A student's function was "
        f"measured as {v.verdict}" + (f"; the assignment requires {v.expected}" if v.expected else "") +
        ". Evidence: " + "; ".join(v.notes) + ".\n"
        "In at most 3 sentences, explain to the student WHY the code has this complexity, pointing at "
        "the specific line or pattern. If it misses the target, give a hint toward a faster approach "
        "without writing the solution.\n\nCode:\n" + source
    )
    body = json.dumps({"model": model, "prompt": prompt, "stream": False,
                       "options": {"temperature": 0.2}}).encode()
    req = urllib.request.Request(host + "/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())["response"]
    except Exception as e:  # LLM is optional: grading still works without it
        return f"(LLM explanation unavailable: {e.__class__.__name__})"
