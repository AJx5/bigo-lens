"""Example "student submissions" for the demo. Each one takes a single argument."""


def has_duplicate_nested(xs):            # O(n^2): compare every pair
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] == xs[j]:
                return True
    return False


def has_duplicate_set(xs):               # O(n): one pass with a set
    seen = set()
    for x in xs:
        if x in seen:
            return True
        seen.add(x)
    return False


def has_duplicate_sort(xs):              # O(n log n): sort, then scan neighbours
    ys = sorted(xs)
    for i in range(1, len(ys)):
        if ys[i] == ys[i - 1]:
            return True
    return False


def binary_search(args):                 # O(log n)
    xs, target = args
    lo, hi = 0, len(xs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1


def merge_sort(xs):                      # O(n log n)
    if len(xs) <= 1:
        return xs
    mid = len(xs) // 2
    left, right = merge_sort(xs[:mid]), merge_sort(xs[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            out.append(left[i]); i += 1
        else:
            out.append(right[j]); j += 1
    return out + left[i:] + right[j:]


def fib_naive(n):                        # O(2^n)
    if n < 2:
        return n
    return fib_naive(n - 1) + fib_naive(n - 2)


def fib_loop(n):                         # O(n): modular arithmetic keeps each step O(1)
    a, b = 0, 1
    for _ in range(n):
        a, b = b, (a + b) % 1_000_000_007
    return a


def fib_loop_bigint(n):                  # looks O(n), but big-int additions grow with n -> ~O(n^2)
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def count_pairs_summing_to_zero(xs):     # O(n^2) hidden inside a comprehension
    return sum(1 for a in xs for b in xs if a + b == 0)


# name -> (input generator, target complexity, start size, max size)
DEMO = {
    "has_duplicate_nested": ("distinct_list", "O(n)", 16, 4000),
    "has_duplicate_set": ("distinct_list", "O(n)", 64, 200000),
    "has_duplicate_sort": ("distinct_list", "O(n log n)", 64, 200000),
    "binary_search": ("sorted_list", "O(log n)", 64, 200000),
    "merge_sort": ("list_int", "O(n log n)", 64, 100000),
    "fib_naive": ("int", "O(n)", 4, 40),
    "fib_loop": ("int", "O(n)", 64, 200000),
    "fib_loop_bigint": ("int", "O(n^2)", 256, 200000),
    "count_pairs_summing_to_zero": ("list_int", "O(n^2)", 16, 3000),
}
