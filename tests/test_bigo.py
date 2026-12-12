import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "examples"))

from bigo_lens import GENERATORS, analyze, static  # noqa: E402
from bigo_lens.empirical import fit  # noqa: E402
import submissions as S  # noqa: E402


class StaticTests(unittest.TestCase):
    def test_nested_loops(self):
        self.assertEqual(static.analyze(S.has_duplicate_nested).max_loop_depth, 2)

    def test_comprehension_counts_as_loops(self):
        self.assertEqual(static.analyze(S.count_pairs_summing_to_zero).max_loop_depth, 2)

    def test_recursion_and_halving(self):
        r = static.analyze(S.merge_sort)
        self.assertTrue(r.recursive and r.halves_input)
        self.assertEqual(r.guess(), "O(n log n)")

    def test_double_recursion_is_exponential(self):
        self.assertEqual(static.analyze(S.fib_naive).guess(), "O(2^n)")


class FitTests(unittest.TestCase):
    def check(self, f, label):
        pts = [(n, 1e-6 * f(n) + 1e-7) for n in (64, 128, 256, 512, 1024, 2048, 4096)]
        self.assertEqual(fit(pts)[0].label, label)

    def test_synthetic_curves(self):
        self.check(lambda n: n, "O(n)")
        self.check(lambda n: n * n, "O(n^2)")
        self.check(lambda n: n ** 3, "O(n^3)")

    def test_exponential_base(self):
        pts = [(n, 1e-7 * 1.6 ** n) for n in range(10, 24)]
        best = fit(pts)[0]
        self.assertEqual(best.label, "O(2^n)")
        self.assertAlmostEqual(best.scale, 1.6, places=2)


class EndToEnd(unittest.TestCase):
    def test_linear_vs_quadratic(self):
        v1 = analyze(S.has_duplicate_set, GENERATORS["distinct_list"], expected="O(n)", start=64, max_n=20000)
        v2 = analyze(S.has_duplicate_nested, GENERATORS["distinct_list"], expected="O(n)", start=16, max_n=2000)
        self.assertTrue(v1.passed)
        self.assertEqual(v2.verdict, "O(n^2)")
        self.assertFalse(v2.passed)


if __name__ == "__main__":
    unittest.main()
