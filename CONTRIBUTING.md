# Contributing

```bash
git clone https://github.com/ccomkhj/test_reducer && cd test_reducer
python -m venv .venv && . .venv/bin/activate
pip install -e .
pytest                       # the unit + end-to-end tests (a few seconds)
cd examples/shop && test-reducer   # try it on the demo project
```

## Ground rules

- **Practise what we preach.** Every new test should kill a mutant that no existing test kills. CI runs
  `test-reducer` on this repository, and a PR that adds redundant tests will show up in its report.
  Prefer a new `parametrize` case over a new test function.
- **Zero runtime dependencies besides pytest.** `runner/worker.py` runs inside users' test processes,
  possibly under a different interpreter: keep it standard-library only and cheap to import.
- **Extend through the registries** (operators, reporters, strategies) rather than adding special cases
  to the pipeline. See "Extending" in the README.
- **`report.json` is a public contract.** Add fields freely. If you rename or remove one, bump
  `SCHEMA_VERSION` in `model.py`.

## Good first issues

- A new mutation operator (e.g. `min` ↔ `max`, `[]` → `None`, slice boundaries)
- A new report format (JUnit XML, SARIF for GitHub code scanning, HTML)
- The roadmap items in the README
