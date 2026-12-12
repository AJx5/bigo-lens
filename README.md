# bigo-lens

**Measure, check and explain the time complexity of student code.**

Autograders check whether code is *correct*. In a data structures course, though, an
O(n²) solution that passes every test still misses the point. bigo-lens grades the
*growth rate*:

1. **Static pass (AST):** finds loop nesting (comprehensions included), self-recursion,
   the number of recursive calls, halving patterns (`n // 2`, `>> 1`) and calls to sort. It never runs the code.
2. **Empirical pass (timing):** runs the function on growing inputs. The size schedule
   adapts, doubling n until runtimes explode and then stepping slowly, so exponential code
   cannot hang the grader. It then fits each complexity class with weighted least squares
   on relative error. Exponential growth is fitted with its own base, so naive
   Fibonacci is reported as about 1.62ⁿ (the golden ratio), not forced into 2ⁿ.
3. **Verdict:** timing decides. If the code's structure points at a class whose fit is
   nearly as good, the structural answer breaks the tie. When the two clearly disagree, the
   tool says so instead of hiding it.
4. **Optional tutor hint:** a *local* LLM (Ollama) writes a three-sentence explanation of
   *why*. The LLM never decides the grade. It only explains a verdict that was measured.

## Demo

```bash
python3 -m bigo_lens --demo              # 9 example submissions, about 1.5 min
python3 -m bigo_lens examples/submissions.py has_duplicate_nested \
    --input distinct_list --expected "O(n)" --explain
```

Real output from the demo:

| Submission | Measured | Target | Result |
|---|---|---|---|
| `has_duplicate_nested` | O(n²) | O(n) | NEEDS WORK |
| `has_duplicate_set` | O(n) | O(n) | PASS |
| `has_duplicate_sort` | O(n log n) | O(n log n) | PASS |
| `binary_search` | O(log n) | O(log n) | PASS |
| `merge_sort` | O(n log n) | O(n log n) | PASS |
| `fib_naive` | O(2ⁿ), base ≈ 1.62 | O(n) | NEEDS WORK |
| `fib_loop` (mod p) | O(n) | O(n) | PASS |
| `fib_loop_bigint` | O(n²) | O(n²) | PASS, and flagged: "code structure suggests O(n), but timings clearly say O(n^2)" |
| `count_pairs_summing_to_zero` | O(n²) | O(n²) | PASS |

`fib_loop_bigint` is the interesting one. The code *looks* linear, but Python's
integers grow with n, so each addition costs more as n grows. A purely static grader
gets this wrong. bigo-lens measures it.

Example tutor hint (llama3.1:8b, running locally):

> The code has a time complexity of O(n^2) because of the nested loops … the line
> `for j in range(i + 1, len(xs)):` is the culprit. To achieve O(n) complexity, consider
> using a set to keep track of the elements you've seen so far …

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Standard library only (Python 3.10+). Ollama is only needed for `--explain`.

## Known limits

- Timing is noisy for sub-microsecond functions. O(log n) vs O(1) is the hardest call, and the
  static tie-break carries much of the weight there.
- O(n) and O(n log n) differ by a slowly growing factor. Telling them apart needs inputs
  that span several orders of magnitude.
- Input generators are chosen by the grader. Worst-case behaviour (for example quicksort on
  sorted input) only shows up if the generator produces worst-case inputs.

## Credit

Inspired by the title of a talk by **Sven Simikin** (Teaching Associate, Computer Science, NYU),
*"Enhancing Homework Autograding with AI-powered Complexity Analysis"*, at an NYU EduGenAI
teaching showcase. No abstract or code from the talk was available. This is an
independent design and implementation built from the title's idea: grade complexity, not only
correctness. The example submissions are original and are not course assignments.

### People and resources

- **Sven Simikin** (Teaching Associate, Computer Science, NYU): the idea of grading complexity, from the talk title above.
- **Prof. Yik-Cheung (Wilson) Tam** (Computer Science, NYU): the Data Structures course whose complexity analysis this tool practices.
- **Models and runtime:** local models served with [Ollama](https://ollama.com): Meta's Llama 3.1 8B ("Built with Llama", used under the Llama 3.1 Community License).
- **Development:** built with [Claude Code](https://claude.com/claude-code) (Anthropic) as an AI pair programmer.

## License

MIT. See [LICENSE](LICENSE).
