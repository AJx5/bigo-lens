"""Command line:  python -m bigo_lens FILE FUNC --input list_int [--expected "O(n)"] [--explain]
               python -m bigo_lens --demo [--explain]"""
import argparse
import importlib.util
import inspect
import os
import sys

from . import GENERATORS, analyze, explain_with_llm, feedback


def load(path):
    spec = importlib.util.spec_from_file_location("submission", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv=None):
    p = argparse.ArgumentParser(prog="bigo_lens")
    p.add_argument("file", nargs="?")
    p.add_argument("func", nargs="?")
    p.add_argument("--input", choices=sorted(GENERATORS), default="list_int")
    p.add_argument("--expected")
    p.add_argument("--start", type=int, default=8)
    p.add_argument("--max-n", type=int, default=200_000)
    p.add_argument("--budget", type=float, default=0.25, help="stop growing n once one call takes this long (s)")
    p.add_argument("--explain", action="store_true", help="add a short tutor hint from a local Ollama model")
    p.add_argument("--model", default="llama3.1:8b")
    p.add_argument("--json", action="store_true")
    p.add_argument("--demo", action="store_true")
    a = p.parse_args(argv)

    jobs = []
    if a.demo:
        mod = load(os.path.join(os.path.dirname(__file__), "..", "examples", "submissions.py"))
        for name, (gen, exp, start, max_n) in mod.DEMO.items():
            jobs.append((getattr(mod, name), gen, exp, start, max_n))
    else:
        if not (a.file and a.func):
            p.error("give FILE and FUNC, or --demo")
        mod = load(a.file)
        jobs.append((getattr(mod, a.func), a.input, a.expected, a.start, a.max_n))

    failed = 0
    for func, gen, exp, start, max_n in jobs:
        v = analyze(func, GENERATORS[gen], expected=exp, budget=a.budget, start=start, max_n=max_n)
        if a.explain:
            v.explanation = explain_with_llm(v, inspect.getsource(func), model=a.model)
        print(v.to_json() if a.json else feedback(v))
        print()
        failed += v.passed is False
    return 1 if failed and not a.demo else 0


if __name__ == "__main__":
    sys.exit(main())
