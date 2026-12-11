<h1 align="center">✂️ test-reducer</h1>

<p align="center">
  <b>Your coding agent wrote 400 tests. You need 60.</b><br>
  Mutation testing finds the tests that actually catch bugs. test-reducer keeps those and deletes the rest.
</p>

<p align="center">
  <a href="https://github.com/ccomkhj/test_reducer/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/ccomkhj/test_reducer/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%20|%203.10%20|%203.11%20|%203.12%20|%203.13-blue">
  <img alt="pytest" src="https://img.shields.io/badge/works%20with-pytest-0A9EDC">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
</p>

```console
$ pip install test-reducer
$ test-reducer

  Suite                29 tests · 23ms
  Mutants              31 mutants · 22 killed · 9 survived
  Score                71.0% mutation score

  ✂  29 → 7 tests  (−76%)   same mutation score, same line coverage

  KEPT (7)  the tests that catch bugs
    tests/test_cart.py
      ✓ test_coupon_applies_discount     only test that kills 3 mutants
      ✓ test_negative_price_raises       only test that kills 2 mutants
      ✓ test_subtotal                    kills 5 mutants; needed for the minimal set
      …
  REDUNDANT (22)  safe to delete
    tests/test_cart.py
      ✗ test_new_cart_has_no_items            kills 0 mutants: assertions are missing or too weak
      ✗ test_free_shipping_large_order        duplicate of test_free_shipping_over_100
      ✗ test_add_negative_quantity_raises     subsumed by test_add_zero_quantity_raises
      ✗ test_subtotal_two_items               subsumed by test_subtotal, test_negative_price_raises
      …
  SURVIVING MUTANTS (9)  bugs no test catches
    shop/cart.py:11  price < 0  →  price <= 0
    shop/cart.py:29  amount >= 50  →  amount > 50
      …
```

<sub>Real output for [`examples/shop`](examples/shop), a small cart module with the kind of tests an eager agent writes.</sub>

## Why

Coding agents write tests quickly and don't know when to stop. The result is suites full of near-copies:
ten tests that call `add()` the same way, `assert result is not None`, `assert isinstance(x, float)`.
These tests slow down CI and make refactoring harder, and the high test count gives false confidence.

**Coverage can't tell you which tests are redundant.** Two tests can execute the same lines while only
one of them checks the result.

test-reducer asks a sharper question: **which tests catch bugs?** It plants hundreds of small bugs
(*mutants*) in your code, records which tests fail for each one, and computes **the smallest set of
tests that still catches every bug the full suite catches** while also covering every line the full
suite covers. Every other test gets a reason for being redundant.

## Quick start

```bash
pip install test-reducer        # or: uvx test-reducer / pipx run test-reducer
cd your-project
test-reducer                    # no config needed
```

test-reducer finds your code (`src/` layout or top-level packages), uses your project's virtualenv (the
active one, `./.venv`, or `./venv`), and runs your existing pytest setup. Your files are never modified
during analysis.

Then pick what to do with the result:

```bash
test-reducer prune             # preview a diff that deletes the redundant tests
test-reducer prune --write     # apply it
pytest --reduced               # or keep them, and only skip them locally / in pre-commit
test-reducer report -f agent   # a prompt for your coding agent: close the gaps, don't bloat the suite
test-reducer report -f markdown > reduction.md   # for a PR description
```

## What it tells you

| Verdict | Meaning | What to do |
|---|---|---|
| ✓ **kept**: *only test that kills N mutants* | Irreplaceable. Remove it and a bug goes unnoticed. | Keep. |
| ✓ **kept**: *only test that runs N lines* | The only test that executes some code. | Keep, and consider strengthening it. |
| ✗ **kills 0 mutants** | Runs your code but notices no change in behaviour: no or weak assertions. | Delete it, or fix its assertions. |
| ✗ **duplicate of X** | Catches exactly the same bugs as X. | Delete it. |
| ✗ **subsumed by X, Y** | X and Y together catch everything this test catches. | Delete it, or merge it into a `parametrize`. |
| 🧟 **surviving mutant** | A bug none of your tests catch. | Write *one* targeted test (`report -f agent` helps). |

## How it works

```
 ┌──────────────┐   ┌───────────────┐   ┌──────────────────────┐   ┌──────────────────┐
 │ 1. baseline  │──►│ 2. mutate     │──►│ 3. kill matrix       │──►│ 4. reduce        │
 │ run tests,   │   │ AST operators │   │ run each mutant      │   │ minimum set      │
 │ per-test     │   │ < → <=, + → -,│   │ against the tests    │   │ cover over killed│
 │ line coverage│   │ return None…  │   │ that execute it      │   │ mutants + lines  │
 └──────────────┘   └───────────────┘   └──────────────────────┘   └──────────────────┘
```

1. **Baseline.** Runs your suite once and records each test's outcome, duration, and the exact lines it
   executes. Per-test coverage uses `sys.monitoring` on Python 3.12+, which is nearly free.
2. **Mutate.** Walks your source AST and generates mutants: boundary shifts, flipped operators,
   negated conditions, `return None`, removed calls, and changed constants. Docstrings, type
   annotations, `if TYPE_CHECKING:`, `__main__` blocks, and `# pragma: no mutate` lines are skipped.
3. **Kill matrix.** Each mutant runs in its own pytest process against only the tests that reach the
   mutated line. Mutants are injected by an import hook, so files on disk never change and runs are
   parallel. A test that hangs under a mutant is stopped by a timeout. A test that fails only because
   the mutated module no longer imports gets no credit for that mutant.
4. **Reduce.** Solves a weighted set-cover problem: required tests first, then a greedy pass, then a
   pass that drops any kept test whose work the others already do. The reduced suite **has the same
   mutation score and the same line coverage** as the full suite (`--no-keep-coverage` drops the
   coverage requirement). Use `--optimize time` to minimise runtime instead of test count.

## Use it in CI

```yaml
# .github/workflows/test-reducer.yml
- uses: actions/checkout@v4
- uses: actions/setup-python@v5
  with: { python-version: "3.13" }
- run: pip install -e . pytest
- uses: ccomkhj/test_reducer@main
  with:
    args: --fail-under 70
```

On GitHub Actions the Markdown report is added to the job summary automatically. `--fail-under`
exits with code 1 when the mutation score drops below the threshold, which also makes a good quality
gate for agent-written PRs.

## Use it with coding agents

```bash
test-reducer report -f agent | claude -p     # or paste it into Cursor / Copilot / Codex
```

The prompt lists each surviving mutant with its source context. It tells the agent to write the
*fewest* tests that kill those mutants, assert exact values, and not repeat checks that already exist.
It also lists the redundant tests. Afterwards, run `test-reducer` again to confirm the score went up and
the new tests aren't redundant.

## Configuration

Everything is optional. Put it in `pyproject.toml`:

```toml
[tool.test-reducer]
source = ["src/mypkg"]               # what to mutate (default: auto-detect)
tests = ["tests"]                    # what to run (default: pytest's own discovery)
exclude = ["src/mypkg/_vendor/*"]    # source globs to skip
python = ".venv/bin/python"          # interpreter with your dependencies (default: auto)
pytest-args = ["-m", "not slow"]
jobs = 8                             # parallel workers (default: CPU count)
keep-coverage = true                 # also preserve line coverage (default: true)
optimize = "count"                   # "count" = fewest tests, "time" = fastest suite
operators = []                       # subset of `test-reducer operators` (default: all)
max-mutants = 500                    # random sample for a quick look on big codebases
fail-under = 70                      # minimum mutation score (%)
plugins = ["myproject.mutators"]     # modules registering custom operators/reporters
```

Most options are also CLI flags: `test-reducer run -h`.

## Extending

test-reducer is a small pipeline with a registry at every stage, so you can add to one stage without
forking the others.

| You want to add | Implement | Register in |
|---|---|---|
| a mutation operator | `Operator.mutate(node)` → `(new_node, description)` | `@test_reducer.mutation.register` |
| a report format | `render(report, **opts) -> str` | `@test_reducer.report.register("name")` |
| a reduction algorithm (ILP, flaky-aware…) | `strategy(problem, optimize) -> kept` | `test_reducer.reduce.STRATEGIES` |
| a test framework / execution model | `Runner` (`run`, `run_mutant`) | `test_reducer/runner/` |

```python
# myproject/mutators.py  ->  plugins = ["myproject.mutators"]
import ast, copy
from test_reducer.mutation import Operator, register

@register
class MinMax(Operator):
    name = "min-max"
    description = "min(...) <-> max(...)"
    node_types = (ast.Call,)

    def mutate(self, node):
        if isinstance(node.func, ast.Name) and node.func.id in ("min", "max"):
            new = copy.copy(node)
            new.func = ast.Name("max" if node.func.id == "min" else "min", ast.Load())
            yield new, f"{node.func.id} -> {new.func.id}"
```

The `.test-reducer/report.json` file (the full kill matrix, coverage, and verdicts) is a stable,
versioned contract. Build dashboards, bots, or IDE integrations on it. The Python API is just as small:

```python
from test_reducer import Config, analyze

report = analyze(Config.load("path/to/project"))
print(report.summary.mutation_score, [t.nodeid for t in report.redundant])
```

<details>
<summary><b>Code map</b></summary>

```
src/test_reducer/
├── cli.py             commands: run · report · prune · operators
├── config.py          pyproject + CLI settings, source auto-detection
├── core.py            the pipeline: baseline → mutants → kill matrix → reduction → Report
├── model.py           Report / TestResult / Mutant (JSON contract)
├── mutation/          AST mutation operators (registry) and engine
├── runner/            pytest subprocess runner + in-process worker plugin (coverage, mutant import hook)
├── reduce.py          set-cover strategies (registry)
├── report/            console · markdown · json · agent renderers (registry)
├── prune.py           AST-based deletion of redundant tests
└── pytest_plugin.py   `pytest --reduced`
```
</details>

## Good to know

- **"Redundant" means redundant for catching these mutants.** A test can still matter for things
  mutants don't model: performance, real network or database integration, or documenting an API.
  `prune` shows you a diff first, so review it like a pull request.
- **Survivors are sometimes equivalent mutants.** These are changes that can't alter behaviour, such as
  `raise KeyError` → `pass` right before a `del` that raises `KeyError` anyway. Mark the line
  `# pragma: no mutate` to silence it.
- **Tests that fail or are skipped in the baseline run are never touched.** Flaky tests can produce
  false kills, so fix or deselect them first (`--pytest-args "-m 'not flaky'"`).
- **It's thorough, not instant.** Each mutant costs one pytest start-up plus the tests that reach it.
  For large codebases, start with `--max-mutants 300` to get a quick estimate, then run the full
  analysis in CI.
- **Parametrized tests** are pruned only when every case is redundant. Otherwise the redundant cases are
  listed for you to remove by hand.

## How is this different from mutmut / cosmic-ray / mutatest?

Those tools are good at producing a **mutation score**, which tells you how strong your suite is.
test-reducer uses the same signal to **act** on your suite: it identifies which individual tests carry
that score, deletes the ones that don't, and gives a reason for each decision. Mutation testing has
traditionally been used to add tests. test-reducer also uses it to remove them.

## Roadmap

- [ ] Incremental runs: reuse results for unchanged files and tests
- [ ] `--diff main`: analyse only the tests and code changed in a PR ("which of the 30 tests the agent just added are redundant?")
- [ ] Fork-server runner (no interpreter start-up per mutant)
- [ ] Exact ILP strategy for small suites
- [ ] Merge suggestions: turn duplicate groups into one `parametrize`d test
- [ ] `unittest` runner

Ideas and PRs welcome. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
