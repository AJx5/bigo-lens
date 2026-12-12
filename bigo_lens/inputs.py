"""Input generators keyed by name. Each takes n and returns one fresh input."""
import random

_rng = random.Random(210)
_sorted_cache = {}


def _sorted_list(n):
    # read-only input: share one list per n and vary only the target, so building inputs stays cheap
    xs = _sorted_cache.setdefault(n, list(range(0, 2 * n, 2)))
    return xs, _rng.randrange(0, 2 * n)


GENERATORS = {
    "int": lambda n: n,
    "list_int": lambda n: [_rng.randint(0, 10 * n) for _ in range(n)],
    "sorted_list": _sorted_list,
    "distinct_list": lambda n: _rng.sample(range(10 * n + 10), n),
    "string": lambda n: "".join(_rng.choice("abcde") for _ in range(n)),
}
