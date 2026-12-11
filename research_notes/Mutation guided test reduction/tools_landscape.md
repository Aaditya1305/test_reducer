# Tools Landscape: Mutation Testing and Test-Redundancy Tools (positioning "test-reducer")

Checked 2026-12-11. Star counts come from the github.com repository pages fetched that day, and GitHub shows them rounded (for example "1.6k"). Release versions and dates come from the PyPI JSON API (`https://pypi.org/pypi/<pkg>/json`) on the same day.

Network limits during research: api.github.com refused unauthenticated repository access for this session, and the following hosts did not resolve or were blocked: stryker-mutator.io, pitest.org, nwyin.github.io (irradiate docs), and hn.algolia.com. Facts from those sites come from search-result snippets or GitHub-hosted copies of the docs. Each such fact is marked.

---

## Q1. Python mutation-testing tools: architecture, status and features (mutmut v3 in depth)

### Takeaway
mutmut (about 1.6k stars, v3.10.0 released 2026-12-02) is the established Python tool. Its v3 design copies the source into `mutants/` and wraps each function in a trampoline that switches between the original and the mutants at runtime. It forks one process per mutant (spawn on Windows). It collects per-test "which test reaches which function or line" stats, but it does not publish a per-test kill matrix. In 2026 a group of new fast-first tools appeared: pytest-gremlins, irradiate, pytest-leela, and mutation.py. None of them targets test-suite reduction. The one tool aimed at redundancy is pytest-deduplicate (5 stars), which is coverage-overlap first and uses mutation only as a small experimental sample.

### Cited Findings

**mutmut (boxed/mutmut)**
- About 1.6k stars, 211 forks, 61 open issues, 22 PRs, BSD-3-Clause license (2026-12-11) — [GitHub](https://github.com/boxed/mutmut)
- Latest release is 3.10.0 (2026-12-02). The first release was 0.0.1 on 2016-12-01 — [PyPI JSON](https://pypi.org/pypi/mutmut/json)
- Advertised features: it remembers completed work so you can run incrementally, it "Knows which tests to execute", it has an interactive terminal UI, and it runs in parallel — [PyPI description](https://pypi.org/project/mutmut/)
- **Architecture, phases of `mutmut run`:** (1) generate mutants, (2) collect tests and stats, (3) load previous results from `.meta` files, (4) run the clean tests with all mutants disabled, (5) run a forced-fail check where every mutant raises and at least one test should fail, (6) run mutation testing — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)
- **The mutants/ copy:** phase one creates `mutants/` (configurable via `mutants_dir`), copies `source_paths` into it, and mutates the copies. `also_copy` paths, guessed test dirs and some project files are copied too. "If a mutant is not enabled, it will run the original code." — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)
- **Mutation switching:** "The active mutant is stored in process-local state (and mirrored to the `MUTANT_UNDER_TEST` environment variable)." — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst). The README mentions "trampolines" by name: with `# pragma: no mutate block` on a def or class, "no trampoline is generated" — [PyPI description](https://pypi.org/project/mutmut/)
- **Stats and test selection:** mutmut runs all tests and records which tests execute which mutants, plus each test's duration, in `mutants/mutmut-stats.json`. On Python 3.12+, `mutmut.reachability` uses `sys.monitoring` to record which lines of each mutated function each test runs, so "a mutant only gets the tests that run the statement it changes". Tests for each mutant are sorted by runtime, and results are stored in `.meta` files next to the mutated sources — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)
- **Process isolation:** "Every mutant is tested in its own process." There are three runners. `ForkRunner` forks from the main process, which has already imported pytest. `ForkServerRunner` keeps pytest out of the main process: a fork server imports pytest once and forks a worker per mutant, streaming results over a pipe. `SpawnRunner` starts a new Python process per mutant on Windows and reads the verdict from the exit code — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst). The README says to "Start with `fork`" and switch to forkserver if test setup is not fork-safe. With `fork`, "if your test setup … is not fork-safe, the workers can hang, segfault, or report nonsense." `setproctitle` is disabled by default on macOS because its CoreFoundation calls segfault after fork — [PyPI description](https://pypi.org/project/mutmut/)
- **Windows:** current docs say "Mutmut runs on Linux, macOS and Windows. Windows has no `fork`, so there mutmut starts a new Python process for every mutant, which is slower." — [PyPI description](https://pypi.org/project/mutmut/). This **conflicts** with older claims. One search snippet of the docs says you "must run inside WSL" ([search snippet of mutmut docs](https://mutmut.readthedocs.io)), and pytest-gremlins' comparison table lists mutmut as "Unix/WSL only (requires `fork()`)" ([pytest-gremlins README](https://github.com/mikelane/pytest-gremlins)). These look like they predate the SpawnRunner.
- **Limitation:** "If you want to mutate code outside of functions, you can try using mutmut 2, which has a different execution model than mutmut 3+." — [PyPI description](https://pypi.org/project/mutmut/)
- **Config:** mutmut reads `[mutmut]` in `setup.cfg` or `[tool.mutmut]` in `pyproject.toml`. In pyproject, paths must be arrays, for example `source_paths = [ "src/" ]` (the older key was `paths_to_mutate`). Other keys include `pytest_add_cli_args`, `pytest_add_cli_args_test_selection`, `pytest_add_cli_args_clean_run` (for example `-n auto` for xdist), `pytest_add_cli_args_stats_run` ("under pytest-xdist each worker records its tests and returns them to mutmut"), and `also_copy` — [PyPI description](https://pypi.org/project/mutmut/)
- **Filters:** `mutate_only_covered_lines` uses coverage.py, which runs in a forked child because "some native extensions do not survive" a re-import in the main process ([ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)). `type_check_command` drops mutants that mypy or pyrefly already reject. `# pragma: no mutate`, `no mutate block` and `start`/`end` skip code — [PyPI description](https://pypi.org/project/mutmut/)
- **browse TUI:** "use `mutmut browse` where you can see the mutants, retest them". When a code-removing mutant survives, browse "hides the other mutants inside that code, because they are shadowed by it" (press `s` to show them). Press `f` to retest a function and `m` to retest a module. You can apply a mutant to disk from browse or with `mutmut apply <mutant>`. The docs warn: "You should REALLY have the file you mutate under source code control and committed before you apply a mutant!" — [PyPI description](https://pypi.org/project/mutmut/)
- mutmut 3 depends on libcst. Platforms without a prebuilt libcst wheel (for example x86_64-darwin) need a Rust toolchain — [PyPI description](https://pypi.org/project/mutmut/)
- "Between runs, mutmut only re-tests mutants in functions whose source changed." It has separate change detection for dependency and config files — [PyPI description](https://pypi.org/project/mutmut/)
- Known issue: mutmut 3.5 calls `multiprocessing.set_start_method('fork')` at module level, which fails with "context has already been set" when the trampoline re-imports the module during stats collection — [search snippet, user report](https://tomrussobuilds.github.io/orchard-ml/guide/MUTANTS/)
- An open issue, **#444 "Add description why each mutant got killed"**, ranks high in mutmut's issues sorted by 👍. It is close to test-reducer's "explain why" goal — [mutmut issues by reactions](https://github.com/boxed/mutmut/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)

**cosmic-ray (sixty-north/cosmic-ray)**
- About 670 stars, 1,179 commits, 50 open issues, MIT license, Python 3.9+, with a Windows badge — [GitHub](https://github.com/sixty-north/cosmic-ray). Latest release 8.9.0 (2026-11-10), first release 2015 — [PyPI JSON](https://pypi.org/pypi/cosmic-ray/json)
- Architecture: pluggable operator classes. A **session** is a SQLite database that "records the work that needs to be done for a run", so runs can be resumed. The workflow is `new-config`, `init`, `exec`, `cr-report`. The **local distributor "modifies an existing copy of the code in place"** and runs serially. The **HTTP distributor** sends work to pre-started remote workers, each with its own copy of the code. The docs say config options are "not well documented" — [docs/concepts.rst](https://github.com/sixty-north/cosmic-ray/blob/master/docs/source/concepts.rst)
- A third-party adapter, `cosmic-ray-to-mutation-elements-adapter` (2025-08), converts cosmic-ray results to Stryker's mutation-testing-elements format — [PyPI JSON](https://pypi.org/pypi/cosmic-ray-to-mutation-elements-adapter/json)
- pytest-gremlins says Cosmic Ray has "Complex setup; distributed mode requires Celery". That is a competitor's claim. The current concepts doc names local and HTTP distributors, not Celery — [pytest-gremlins README](https://github.com/mikelane/pytest-gremlins); [concepts.rst](https://github.com/sixty-north/cosmic-ray/blob/master/docs/source/concepts.rst)

**mutatest**
- Last release 3.1.0 on 2022-02-20 (unmaintained) — [PyPI JSON](https://pypi.org/pypi/mutatest/json). AST-based. "No source code modification, only the `__pycache__` is changed." Uses coverage to make "only meaningful mutants" and supports random sampling — [PyPI description](https://pypi.org/project/mutatest/). A fork, `mutatest2` 4.0.1, appeared on 2026-04-13 — [PyPI JSON](https://pypi.org/pypi/mutatest2/json)

**MutPy**
- Last release 0.6.1 on 2019-11-17. A fork, `mutpy-pynguin` 0.7.1, was released 2021-09-16 — [PyPI JSON MutPy](https://pypi.org/pypi/MutPy/json), [PyPI JSON mutpy-pynguin](https://pypi.org/pypi/mutpy-pynguin/json). pytest-gremlins describes it as "Unmaintained (last update 2019), Python 3.4-3.7 only" — [pytest-gremlins README](https://github.com/mikelane/pytest-gremlins)

**poodle (WiredNerd/poodle)**
- 1.4.0 released 2026-10-31, first released 2023-12. Python 3.11–3.15. Multi-threaded, "highly configurable", pluggable, with Text/HTML/JSON reports and `--fail_under` — [PyPI](https://pypi.org/pypi/poodle/json)

**pytest-gremlins (mikelane/pytest-gremlins), new in 2026**
- About 68 stars ([GitHub](https://github.com/mikelane/pytest-gremlins)). 1.0.0 was released 2026-01-27 and 1.15.1 on 2026-12-04 ([PyPI JSON](https://pypi.org/pypi/pytest-gremlins/json))
- A native pytest plugin (`pytest --gremlins`). It uses "Mutation Switching - Instrument once, toggle mutations via environment variable", coverage-guided selection ("10-100x fewer test executions"), content-hash incremental caching, and parallel workers. The benchmark is self-reported on a synthetic project: sequential runs are 0.84x mutmut's speed (slower, "subprocess isolation overhead"), parallel runs 3.73x faster, and parallel with cache 13.82x faster. The README itself flags these numbers: "TODO: verify benchmark — these numbers predate mutmut v3 parallelization". It has no per-test kill or redundancy features — [README](https://github.com/mikelane/pytest-gremlins)

**irradiate (nwyin/irradiate), new in 2026**
- 0.1.0 released 2026-03-23 and 0.4.3 on 2026-04-05. "Fast mutation testing for Python, written in Rust." — [PyPI JSON](https://pypi.org/pypi/irradiate/json)
- Uses "pre-warmed pytest workers with fork-per-mutant execution. Pytest starts once." It has a tree-sitter parser, 38+ operators, a "descriptor-aware trampoline" for property/classmethod/staticmethod, a mypy filter that claims "~35% fewer test runs on typed codebases", `--diff main`, SHA-256 content-addressed caching, `--sample`, and a `--fail-under` GitHub Action. Its JSON report uses "Stryker mutation-testing-report-schema v2". `--isolate` and `--verify-survivors` address "false negatives from warm-session state leakage". "irradiate's trampoline architecture and mutation operator design are informed by mutmut" — [PyPI description](https://pypi.org/project/irradiate/)
- Its comparison table claims mutmut does "`pytest.main()` per mutant (~200ms each)", has "Incremental: no", and has "Reports: Terminal only". This **conflicts** with mutmut's current docs, which describe fork per mutant, incremental re-tests and badge export. Treat it as dated or partisan — [irradiate](https://pypi.org/project/irradiate/) vs [mutmut](https://pypi.org/project/mutmut/)

**pytest-leela (markng/pytest-leela), new in 2026**
- 0.1.0 released 2026-02-18 and 0.26.3 on 2026-12-11. "Type-aware mutation testing", Python 3.12+. "Type annotations prune unsuitable mutations, and **import hooks apply changes without editing source files**." It writes an HTML report, and "surviving mutants fail the session" — [PyPI](https://pypi.org/pypi/pytest-leela/json)

**mutation (amirouche/mutation.py)**
- 0.6.0 released 2026-03-08. A single-file tool storing results in `.mutation.db` SQLite. It only mutates covered code and has a "`mutation replay`" guided workflow ("Less like a dashboard, more like an interactive rebase") — [PyPI](https://pypi.org/project/mutation/)

**Other 2026 PyPI entries (mostly early):** mutation-testing 0.1.0 ("Runtime mutation injection", 2026-02), mutate4py 0.4.3 (2026-12-11, "embedded-in-source manifest"), mutantlens 0.0.1 (2026-10), pytest-bit-mutant 0.1.0 (bytecode rewriting of bitwise ops, 2026-10), pytest-spark-mutation-testing 1.0.1 (mutates Catalyst plans, 2026-09), and universalmutator 1.14.1 (regex-based, multi-language, 2026-05). Older: pytest-mutagen 1.3 (2020), xmutant 0.3 (bytecode, 2017) — [PyPI JSON for each](https://pypi.org/simple/) (from a name scan of the PyPI simple index plus per-package JSON)

### Inferences
- mutmut v3 already does most of what test-reducer needs internally: mutation switching, per-test reachability, and a test list per mutant. But it stops at the first killing test (test selection plus fail-fast) and only exposes a per-mutant status. test-reducer either needs a "run all covering tests per mutant" mode (a full kill matrix) or must drive mutmut-style switching itself. mutmut's open #444 shows users want to know *which test killed which mutant and why*.
- The Python space is crowded with "fast mutation score" tools (gremlins, irradiate, leela, poodle). test-reducer should not compete on score speed. It should consume a kill matrix and focus on redundancy, explanation and gaps. It could also use the Stryker JSON schema as an input/output interchange format, since irradiate and the cosmic-ray adapter already emit it.
- Speed claims across these tools are self-reported and often benchmarked against older mutmut versions. Do not cite them as facts.

### Gaps
- I could not get star counts for mutatest, MutPy, poodle, irradiate, pytest-leela or mutation.py (no API access, and pages were not fetched).
- I could not read mutmut's trampoline implementation (`trampoline` code or libcst usage) directly. ARCHITECTURE.rst does not use the word "trampoline", and only the README pragma section does.
- I did not find a "mutant schemata" description in mutmut's own docs. The schemata or switching equivalence is an inference from "process-local state … MUTANT_UNDER_TEST".
- I did not verify a src-layout-specific mutmut issue. The top-reacted list included #414 "Clearly document what `paths_to_mutate` does (or rename it)" and #504, a Django recipe.

---

## Q2. Per-test coverage infrastructure in Python (pytest-testmon, pytest-cov contexts, coverage.py dynamic contexts)

### Takeaway
Per-test coverage is well supported: coverage.py dynamic contexts, pytest-cov `--cov-context=test`, and testmon's dependency DB. It is the cheap first stage for redundancy candidates and for mutant-to-test selection. On Python 3.14 the default `sysmon` core does not support explicit context switching, which a tool must handle.

### Cited Findings
- coverage.py dynamic contexts are mainly used to answer "what test ran this line?" There are three ways to set them: `[run] dynamic_context = test_function`, a plugin, or a runner calling `Coverage.switch_context()`. pytest-cov's `--cov-context` "uses this to set the dynamic context for each test". `coverage html --show-contexts` annotates each line with the contexts that ran it. Code that runs before any context is set is recorded under the empty context. The `.coverage` file is SQLite — [coverage.py docs/contexts.rst](https://github.com/coveragepy/coveragepy/blob/main/doc/contexts.rst)
- coverage 7.18.0 was released 2026-11-29, and pytest-cov 7.1.0 on 2026-03-21 — [PyPI coverage](https://pypi.org/pypi/coverage/json), [PyPI pytest-cov](https://pypi.org/pypi/pytest-cov/json)
- pytest-deduplicate reports that "Python 3.14's default `sysmon` core does not support explicit context switching or the same complete arc observations", so it forces coverage.py's tracing core. Its default collector keeps one coverage run and switches contexts per test node ID, with separate setup, call and teardown contexts. It can also import `pytest --cov-context=test` data, including from xdist runs — [pytest-deduplicate PyPI](https://pypi.org/project/pytest-deduplicate/)
- pytest-testmon has about 1.1k stars ([GitHub](https://github.com/tarpas/pytest-testmon)), and 2.4.2 was released 2026-12-08 ([PyPI JSON](https://pypi.org/pypi/pytest-testmon/json)). It "automatically selects and re-executes only tests affected by recent changes". Its dependency DB is stored in `.testmondata`, and it claims "Millions of CI jobs use testmon" — [PyPI description](https://pypi.org/project/pytest-testmon/)
- Related change-based selectors: pytest-impacted 0.47.3 (2026-12-09; git, AST and dependency graph) and pytest-picked 0.5.1 (2024-11) — [PyPI pytest-impacted](https://pypi.org/pypi/pytest-impacted/json), [PyPI pytest-picked](https://pypi.org/pypi/pytest-picked/json)
- mutmut on 3.12+ uses `sys.monitoring` for per-test line reachability instead of coverage.py — [mutmut ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst)

### Inferences
- test-reducer can use per-test coverage, through pytest-cov contexts or `sys.monitoring`, to prune the mutant×test matrix. It only needs to run test t on mutant m if t reaches m's line. That gives the full kill matrix at a fraction of the naive cost.
- Separating setup, call and teardown coverage (as pytest-deduplicate does) matters for fixture-heavy suites. Otherwise fixture code makes unrelated tests look like they cover the same lines.

### Gaps
- I did not read testmon's "Determining affected tests" blog (testmon.org was not fetched), so its method-fingerprint details are unverified here.

---

## Q3. JS/TS: StrykerJS and mutation-testing-elements (incl. per-test effectiveness)

### Takeaway
StrykerJS (about 3.5k stars) introduced mutation switching in v4 (2020). It supports `coverageAnalysis: perTest` and `--incremental`. The shared mutation-testing-elements report schema records `killedBy` and `coveredBy` per mutant, and defines **test states** (Killing, Covering, Not covering). That is the closest mainstream feature to "test effectiveness per test", but it does not report redundancy.

### Cited Findings
- StrykerJS has about 3.5k stars, 327 forks and 27 watchers (2026-12-11) — [GitHub](https://github.com/stryker-mutator/stryker-js). mutation-testing-elements has about 31 stars — [GitHub](https://github.com/stryker-mutator/mutation-testing-elements)
- **Mutation switching (Stryker 4.0):** earlier versions made a copy of the source per mutant. 4.0 inserts all mutants at once, with one active at a time, checked via a global `activeMutant`. The code is built or transpiled once, so webpack "only needs to run once". Mutants that fail type checking become invalid and are excluded from the score. Mutants that run at startup ("static mutants") cannot be switched at test time and may be reported as Ignored — [search summary of Stryker blog "announcing stryker 4 mutation switching"](https://stryker-mutator.io/blog/announcing-stryker-4-mutation-switching) (host blocked, so this is snippet-level); [static mutants docs](https://stryker-mutator.io/docs/mutation-testing-elements/static-mutants); tracking issue #1514 "Implement mutation switching" — [GitHub issues](https://github.com/stryker-mutator/stryker-js/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- `coverageAnalysis: perTest` analyses coverage per test so only covering tests run per mutant. `off` reruns the whole suite per mutant. In Stryker core 8.6, `mutant-test-planner.ts` runs per-test-covered mutants with runtime activation and a test filter — [search summary: unpkg stryker-schema / mutant-test-planner](https://app.unpkg.com/@stryker-mutator/core@8.6.0/files/src/mutants/mutant-test-planner.ts)
- `--incremental` "tracks changes to code and tests and only runs mutation testing on the changed code". It stores results in `reports/stryker-incremental.json` by default, and `--force` reruns everything — [Stryker incremental docs (snippet)](https://stryker-mutator.io/docs/stryker-js/incremental/)
- **Test states**, quoted: "Killing: The test is killing at least one mutant. This is what you want." "Covering: The test is covering mutants, but not killing any of them. The coverage information should be available per test to provide this test state." "Not covering: The test is not even covering any mutants." Mutation score is `detected / valid * 100`. There is also a "mutation score based on covered code" (`detected / covered`). Timeout counts as detected, and runtime or compile errors are excluded — [mutant-states-and-metrics.md](https://github.com/stryker-mutator/mutation-testing-elements/blob/master/docs/mutant-states-and-metrics.md)
- Schema fields per mutant: `killedBy` lists the tests that killed it and `coveredBy` lists the tests that executed it. This comes from a **secondary** source (a third-party skill describing the report schema) and should be verified against the JSON schema — [tessl.io mutant-survival-triage](https://tessl.io/registry/testland/mutant-survival-triage)
- Top StrykerJS issues by 👍 include: vitest support (#3465), "Ignore specific mutations" (#1472, 38 comments), jest hot reload (#3455), Bun runner (#4439, open), `--incremental` (#2753), "Stryker run succeeds when the initial test run fails" (#1996), TypeScript 7 migration (#6110, open), mutation switching (#1514), ESM support, "Ignore function with comment" (#1174), "Exclude mutation types" (#13), "Allow users to ignore mutants based on heuristics" (#3229), and "Mutate only modified files (based on git)" (#551) — [GitHub issues sorted by reactions](https://github.com/stryker-mutator/stryker-js/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- The dashboard badge is shown in the mutation-testing-elements README, linked to the Stryker dashboard for `master`. StrykerJS issue #1792 added CI support (GitHub Actions, GitLab, Azure) for dashboard reporters — [mutation-testing-elements GitHub](https://github.com/stryker-mutator/mutation-testing-elements); [issues](https://github.com/stryker-mutator/stryker-js/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)

### Inferences
- Stryker's "Covering but not killing" test state is a crude redundancy or weak-test signal. test-reducer can go further: report tests whose kill set is a subset of others' (redundant), tests that uniquely kill mutants (essential), and covering-only tests (assertion-free or weak).
- Emitting or consuming the mutation-testing-elements JSON (with `killedBy` and `coveredBy`) lets test-reducer reuse Stryker's HTML viewer and interoperate with irradiate and cosmic-ray output. But Stryker's default bail-on-first-kill makes `killedBy` incomplete. A complete matrix needs "disable bail". I believe a `disableBail` option exists, but I could not verify it (docs host blocked).
- The top complaints (ignoring or excluding mutants, initial-run failures passing silently, runner support) show that noise control and correct baseline handling matter more to users than raw features.

### Gaps
- I could not read stryker-mutator.io docs directly (host blocked). I did not verify whether the HTML report has a dedicated "Tests" tab, or the exact `disableBail` semantics.
- Thumbs-up counts were not visible on the issues pages. The ordering is GitHub's sort, but the counts are unknown.

---

## Q4. Java: PIT/pitest, Descartes, Major

### Takeaway
PIT (about 1.9k stars, release list topped by 1.30.2) is the JVM standard. Bytecode mutation, incremental history and pluggable test prioritisation are documented. Per-test kill data beyond the first killer comes only through the undocumented, "academic" `fullMutationMatrix` option, which is XML-only and unreliable with incremental mode. Descartes (about 128 stars) offers extreme mutation (method-body removal) to find pseudo-tested methods, a useful cheap pre-pass concept.

### Cited Findings
- pitest has about 1.9k stars, and the top release in the list is 1.30.2. Incremental analysis arrived in 0.29 (`historyInputLocation`/`historyOutputLocation`). User-defined test prioritisation came in 0.32. In 1.14.4, "prioritizes the test that previously killed a mutant when history files are used". 1.23.0 moved default history analysis into a plugin. The release notes reference Arcmutate plugins (Kotlin plugin, "arcmutate accelerator") — [GitHub](https://github.com/hcoles/pitest)
- `fullMutationMatrix` is "not really supported or documented … added for academic use". With it, "pitest will keep running tests after a killing one is found". The details are "available in the XML output (but not in other formats)", and combining it with other formats errors out. With incremental, a user reported that survivors show `numberOfTestsRun=0` and an empty `<succeedingTests>`. The maintainer said it "is not guaranteed to interact correctly with other features designed for day to day development" — [pitusers: FullMutationMatrix + incremental](https://groups.google.com/g/pitusers/c/TWUasVV6nKo); [pitusers: Lax or slack unit tests](https://groups.google.com/g/pitusers/c/BmtLuzdBo6Q) (via search summary)
- The maintainer's position is that identifying every test that could kill a mutant is too expensive for normal use and won't be built in, but a custom test prioritiser plugin can change the behaviour. An issue reports `MutationResult.getSucceedingTests()` returning empty — [pitusers](https://groups.google.com/g/pitusers/c/BmtLuzdBo6Q); [lightrun mirror of pitest issue](https://lightrun.com/answers/hcoles-pitest-mutationresultgetsucceedingtests-always-returns-empty-list) (via search summary)
- Descartes has about 128 stars, and its README snippet references Descartes 1.3.34 with PIT 1.20.2. It is a PIT mutation engine implementing extreme mutation, meant to find "the worst-tested methods" — [GitHub](https://github.com/STAMP-project/pitest-descartes). Extreme mutation "replaces the body of a method by one simple return instruction or just removes all instructions". A method is **pseudo-tested** when "no test case fails on any of the variants" (the term comes from Niedermayr et al.). Descartes outputs a JSON report of pseudo- and partially-tested methods — [Descartes paper, arXiv 1811.03045](https://ar5iv.arxiv.org/html/1811.03045)
- Follow-up research extends this to the statement level and reports that method-level extreme mutation "misses 48% of the pseudo-tested statements" in methods it classifies as required — [Maton, Kapfhammer, McMinn (White Rose)](https://eprints.whiterose.ac.uk/216881/1/paper.pdf) (via search summary)
- Noemmer et al. (Teamscale/CQSE) evaluated test-suite minimization algorithms on OSS projects, using PIT to measure fault-detection loss after pruning — [CQSE paper](https://www.cqse.eu/publications/2020-test-suite-minimization-swqd.pdf) (via search summary)

### Inferences
- The fact that PIT's full matrix exists only as an unsupported academic option is a clear market gap. No mainstream tool treats "full mutant × test kill matrix → test-suite analysis" as a first-class, supported feature. test-reducer can own that in Python.
- An extreme-mutation pre-pass (replace each function body with `return None` or the default value), as in Descartes and cargo-mutants, is a cheap way to find pseudo-tested functions and coarse redundancy before fine-grained operators run.

### Gaps
- Major (René Just's compiler-integrated mutation framework): I fetched no current source on its stars, release or architecture. I could not verify claims about it.
- I could not reach pitest.org docs (host blocked). The option semantics come from mailing-list threads, not official docs.

---

## Q5. Rust, Go, C/C++, .NET: cargo-mutants, go-gremlins, go-mutesting, ooze, Mull, Stryker.NET

### Takeaway
cargo-mutants (about 1.4k stars) is the UX reference: a zero-config `cargo mutants`, with nextest support and CI docs. Its top requests are about alternative test commands, fewer useless mutants, and using coverage to choose tests. go-gremlins (about 509 stars) reports "tests that reached" each surviving mutant and can confirm kills against flakiness. Mull (about 868 stars) and Stryker.NET (about 2.2k stars) round out the ecosystem.

### Cited Findings
- cargo-mutants has about 1.4k stars, 79 forks and 105 open issues. Quick start is `cargo mutants` from the source dir, and it works with `cargo test` and `cargo nextest run`. CI docs cover PR-incremental and full-branch runs — [GitHub](https://github.com/sourcefrog/cargo-mutants)
- Top cargo-mutants issues by 👍: "Option to run alternative or additional test commands" (#413), "Don't mutate `T::default()` to `Default::default()`" (#418), "Better understanding of `cfg` attributes" (#50), "Delete statements" (#180), "**Use coverage data to decide which functions to mutate and which tests to run**" (#24, open), "Avoiding applying mutants which are equivalent to the source" (#25), "Slow on large codebase" (#152), "Mutating const functions can cause the build to hang" (#322) — [GitHub issues by reactions](https://github.com/sourcefrog/cargo-mutants/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- go-gremlins/gremlins has about 509 stars, 333 commits and is in 0.x. Features: `--test-selection` runs only tests that reach each mutant, `--diff` mode, and a JSON report giving each survivor's function, context lines and "**the tests that reached it**". `--confirm-kills` "reruns kills to detect flakiness". `//nomutant` suppresses mutants. Results include NOT COVERED, TIMED OUT and FLAKY states — [GitHub](https://github.com/go-gremlins/gremlins)
- Mull has about 868 stars and an Apache-2.0 license. It describes itself as a "Practical mutation testing and fault injection tool for C and C++" based on LLVM, with "LLVM IR"/"LLVM JIT" in its citation — [GitHub](https://github.com/mull-project/mull)
- Stryker.NET has about 2.2k stars and an Apache-2.0 license. It installs as a dotnet global tool — [GitHub](https://github.com/stryker-mutator/stryker-net)

### Inferences
- What people praise in cargo-mutants (one command, no config) and in gremlins (survivor plus tests-that-reached, flaky confirmation) maps directly to test-reducer's goals: `pytest --reduce`-style zero config, and per-finding evidence that lists the relevant tests.
- Equivalent or useless mutants are a cross-ecosystem complaint (cargo-mutants #418, #25, #315). For redundancy analysis, equivalent mutants are less harmful because no test kills them, so they don't distinguish tests. They still inflate "gap" reports and need filtering (type-check filter, pragmas, sampling).

### Gaps
- I did not fetch stars or status for avito-tech/go-mutesting, zimmski/go-mutesting or gtramontina/ooze. I did not read cargo-mutants DESIGN.md (copy-tree and build-per-mutant details unverified here).

---

## Q6. Existing tools for test redundancy / suite minimization in practice

### Takeaway
In practice there is **no widely adopted OSS tool that deletes or merges redundant tests**. The only Python tool found that targets redundancy is **pytest-deduplicate** (xor2003, about 5 stars, active, 0.3.2 released 2026-12-10). It is coverage-overlap based, with optional stability checks and a small experimental mutation sample, and it explicitly refuses to recommend deletion. Commercial test-intelligence products (Teamscale, Launchable, Develocity) do selection and prioritisation, not redundancy removal. Academic minimizers (ATSM, Testler, Randoop-TSR, EvoSuite's internal minimization) exist but are research-grade.

### Cited Findings
- **pytest-deduplicate**: "Reports observed test coverage overlap with optional stability and mutation checks". 0.3.2 was released 2026-12-10, first release 2023-08-07 — [PyPI JSON](https://pypi.org/pypi/pytest-deduplicate/json). About 5 stars and 67 commits — [GitHub](https://github.com/xor2003/pytest_deduplicate)
  - Finding codes: W001 "Identical observed file-and-arc sets". W002 "Coverage contained in the union of smaller observations". W003 "Coverage contained in another observation". Each has a review question, for example "Do the assertions protect different requirements or inputs?" — [PyPI description](https://pypi.org/project/pytest-deduplicate/)
  - "Matching coverage does not prove equivalent assertions, inputs, side effects or testing value. Findings are review candidates, not instructions to delete tests." "The reports are independent candidates, not a coordinated removal plan or a minimal set cover." "No status authorizes automatic removal." — [PyPI description](https://pypi.org/project/pytest-deduplicate/)
  - Stability check (`--stability-runs`): reruns candidates in isolation and in original, reversed and shuffled order, then labels them `stable_in_checked_runs`, `unstable` or `inconclusive`. Isolation failures are treated as order-dependency evidence — [PyPI description](https://pypi.org/project/pytest-deduplicate/)
  - Experimental fault sampling (`--mutations N`): single-line arithmetic, comparison and constant changes on observed lines, which is "a bounded fault sample, not a complete mutation-testing engine or a mutmut integration". It copies the project to temp dirs and runs each test/mutant trial "in a fresh copy and process", repeated at least twice. Outcomes are `killed`, `survived`, `not_reached`, timeout and error. "Only a failed test call that reached the mutation counts as a kill." `same_on_sampled_mutants` "never establishes equivalence" — [PyPI description](https://pypi.org/project/pytest-deduplicate/)
  - It flags `fixture_only` tests (a passing test with fixture setup coverage and zero direct arcs). Assessment statuses are `unchecked`, `stable_coverage_only`, `consistent_in_checked_sample`, `different_fault_detection`, `unstable` and `incomplete`. It can import `--cov-context=test` and xdist data. Output is JSON plus HTML — [PyPI description](https://pypi.org/project/pytest-deduplicate/)
- **Teamscale**: Pareto Testing reorders tests to build a smoke suite that, in Teamscale's words, finds "90% of the bugs in only 11% of the time". Teamscale's FAQ says neither Pareto Testing nor Test Impact Analysis assesses test redundancy or quality, and suggests reviewing the tests Pareto ranks last. Test Gap Analysis shows untested changes but does not assess test quality — [Teamscale test selection](https://teamscale.com/features/test-selection); [Teamscale FAQ](https://teamscale.com/faq) (via search summary)
- Teamscale-affiliated research describes minimization as finding "redundant tests that have little to no impact on fault detection capabilities". A master's thesis notes the main difficulty "is determining whether a test case is redundant" — [Noemmer thesis](https://teamscale.com/hubfs/26978363/Publications/noemmer_Masterarbeitl.pdf); [2020 SWQD paper](https://teamscale.com/hubfs/26978363/Publications/2020-test-suite-minimization-swqd.pdf) (via search summary)
- **Launchable**: ML-based predictive test selection trained on about 2 weeks of history, with a configurable confidence target. Gradle Develocity has a similar feature. Facebook published the foundational paper — [Launchable](https://launchableinc.com/predictive-test-selection); [Develocity PTS](https://docs.gradle.com/develocity/predictive-test-selection); [Machalica et al., arXiv 1810.05286](https://arxiv.org/pdf/1810.05286.pdf)
- **Academic tools**: ATSM is a coverage-based minimization framework and tool (JSEP 2024) — [Wiley](https://onlinelibrary.wiley.com/doi/10.1002/smr.2621). Testler does fine-grained minimization of statements within tests, cutting execution time "up to 37%" on 15 OSS projects (ICSE'18) — [paper](https://people.ece.ubc.ca/amesbah/resources/papers/icse18-testler.pdf). Randoop-TSR removes redundant generated tests while preserving coverage and mutation score — [ACM](https://dl.acm.org/doi/fullHtml/10.1145/3545258.3545280). EvoSuite's minimization "removes all statements … that do not contribute to branch coverage and mutation score" — [EvoSuite EMSE'14](https://www.evosuite.org/wp-content/papercite-data/pdf/emse14_mutation.pdf). A greedy minimization study used mutation coverage as the criterion — [TU Graz](https://tugraz.elsevierpure.com/ws/portalfiles/portal/70135366/An_Empirical_Study_of_Greedy_Test_Suite_Minimization_Techniques_Using_Mutation_Coverage.pdf) (all via search summaries)
- Related PyPI tools that are *not* redundancy tools: pytest-smell 1.0.5 (2022, test smell detection) — [PyPI](https://pypi.org/pypi/pytest-smell/json); testmind 0.2.0 (flaky and regression detection from JUnit or CI history) — [PyPI](https://pypi.org/pypi/testmind/json)
- I found no PyPI project named `pytest-redundant`, `test-reducer` or `pytest-test-reducer` (the names return no project in the PyPI JSON API). No "TestKnight" package turned up in the PyPI index name scan — [PyPI JSON API / simple index](https://pypi.org/simple/)

### Inferences
- **Positioning:** test-reducer's niche is open. "Mutation-matrix-based redundancy with explanations" exists only as (a) PIT's unsupported XML matrix, (b) Stryker's coarse Killing/Covering test states, and (c) pytest-deduplicate's coverage-first approach with a 10-mutant experimental sampler. A tool that builds a real per-test kill matrix (reusing mutmut-style switching and per-test reachability), computes subsumption, essential tests and a minimal set cover, and explains each finding ("test A kills only mutants {m1,m2} which B and C also kill") would be differentiated.
- pytest-deduplicate's careful wording ("review candidates, not instructions to delete", explicit statuses, stability and order checks, separation of fixture and call phases) is a good template for test-reducer's safety posture. It is also the closest competitor, so differentiate on depth of mutation evidence and a coordinated reduction plan, which it explicitly does not provide.
- Commercial vendors explicitly do not assess redundancy (Teamscale FAQ). That supports the claim that this is an unserved need, not just an unsolved one.

### Gaps
- I did not find whether SonarQube has a rule for duplicate or redundant *tests*. The search returned nothing relevant, and SonarQube's duplicated-code detection is a general code-duplication metric (not verified here).
- I did not verify whether the ATSM or Testler code is publicly released and maintained.

---

## Q7. Popularity snapshot, user complaints and praised features (comparison table)

### Takeaway
Across ecosystems, the most-requested items are: control over noisy or equivalent mutants (ignore and exclude), config ergonomics (pyproject support was mutmut's #1 👍 issue), incremental or diff-only runs, coverage-guided test selection, explanations of kills, and correct handling of failing baselines. Praise centres on zero-config startup, speed via switching and caching, and interactive triage (mutmut browse, mutation replay).

### Cited Findings

| Tool | Lang | Stars (2026-12-11, approx.) | Latest release (date) | Mutation application | Per-test kill data? | Source |
|---|---|---|---|---|---|---|
| mutmut | Python | ~1.6k | 3.10.0 (2026-12-02) | Copy to `mutants/`, switch via process state / `MUTANT_UNDER_TEST`, fork/forkserver/spawn per mutant | Reachability per test; no published kill matrix | [GH](https://github.com/boxed/mutmut), [PyPI](https://pypi.org/pypi/mutmut/json), [ARCH](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst) |
| cosmic-ray | Python | ~670 | 8.9.0 (2026-11-10) | Edits a code copy in place (local distributor); HTTP workers | Not found | [GH](https://github.com/sixty-north/cosmic-ray), [PyPI](https://pypi.org/pypi/cosmic-ray/json), [concepts](https://github.com/sixty-north/cosmic-ray/blob/master/docs/source/concepts.rst) |
| pytest-gremlins | Python | ~68 | 1.15.1 (2026-12-04) | Instrument once, env-var switching | Not mentioned | [GH](https://github.com/mikelane/pytest-gremlins), [PyPI](https://pypi.org/pypi/pytest-gremlins/json) |
| irradiate | Python (Rust core) | n/a | 0.4.3 (2026-04-05) | Trampolines, fork-per-mutant from warm pytest | Stryker schema v2 JSON | [PyPI](https://pypi.org/project/irradiate/) |
| pytest-leela | Python | n/a | 0.26.3 (2026-12-11) | Import hooks | Not mentioned | [PyPI](https://pypi.org/pypi/pytest-leela/json) |
| poodle | Python | n/a | 1.4.0 (2026-10-31) | Not documented on PyPI | Not mentioned | [PyPI](https://pypi.org/pypi/poodle/json) |
| mutatest | Python | n/a | 3.1.0 (2022-02-20) | Writes `__pycache__` only | No | [PyPI](https://pypi.org/project/mutatest/) |
| MutPy | Python | n/a | 0.6.1 (2019-11-17) | n/a | n/a | [PyPI](https://pypi.org/pypi/MutPy/json) |
| pytest-deduplicate | Python | ~5 | 0.3.2 (2026-12-10) | Fresh project copy per trial (sampled mutants) | Yes (sampled, per test/mutant) | [GH](https://github.com/xor2003/pytest_deduplicate), [PyPI](https://pypi.org/project/pytest-deduplicate/) |
| pytest-testmon | Python | ~1.1k | 2.4.2 (2026-12-08) | n/a (selection) | n/a | [GH](https://github.com/tarpas/pytest-testmon), [PyPI](https://pypi.org/pypi/pytest-testmon/json) |
| StrykerJS | JS/TS | ~3.5k | not captured | Mutation switching (v4+) | `killedBy`/`coveredBy`; test states | [GH](https://github.com/stryker-mutator/stryker-js), [states](https://github.com/stryker-mutator/mutation-testing-elements/blob/master/docs/mutant-states-and-metrics.md) |
| Stryker.NET | C# | ~2.2k | not captured | not captured | not captured | [GH](https://github.com/stryker-mutator/stryker-net) |
| PIT | Java | ~1.9k | 1.30.2 (top of list) | Bytecode | `fullMutationMatrix` (XML, unsupported) | [GH](https://github.com/hcoles/pitest), [pitusers](https://groups.google.com/g/pitusers/c/TWUasVV6nKo) |
| Descartes | Java | ~128 | n/a | Extreme mutation via PIT | Method-level | [GH](https://github.com/STAMP-project/pitest-descartes) |
| cargo-mutants | Rust | ~1.4k | not captured | not captured | not captured | [GH](https://github.com/sourcefrog/cargo-mutants) |
| gremlins | Go | ~509 | 0.x | not captured | "tests that reached" survivor | [GH](https://github.com/go-gremlins/gremlins) |
| Mull | C/C++ | ~868 | not captured | LLVM IR / JIT | not captured | [GH](https://github.com/mull-project/mull) |

- **mutmut top 👍 issues** (mostly closed): pyproject.toml support (#169), HTML reports (#61), HTML broken on 3.11 (#266), "rerun tests without mutation when tests hash changes" (#99), Django recipe (#504, open), mutation prioritisation (#126), Python 3.10+ support (#281, 17 comments), **"Add description why each mutant got killed" (#444, open)**, "Failed to abort an infinite loop" (#103), **"Make it clearer that mutation happens in-place" (#120)** (the v2 era), "How can I reduce the false-positive mutants for strings?" (#175, 21 comments), "Performance optimizations" (#236), "Support mutating changed lines only" (#316), "Issue with mutmut mutation in presence of type hints" (#302, 17 comments), and "Clearly document what `paths_to_mutate` does" (#414) — [GitHub issues sorted by reactions](https://github.com/boxed/mutmut/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- **StrykerJS top 👍 issues**: see Q3 (ignore or exclude mutants, runner support, incremental, initial-run failure handling) — [issues](https://github.com/stryker-mutator/stryker-js/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- **cargo-mutants top 👍 issues**: see Q5 (alternate test commands, fewer useless mutants, coverage-based selection, slowness on large codebases) — [issues](https://github.com/sourcefrog/cargo-mutants/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)
- **Cross-tool research complaints**: equivalent mutants are "futile testing goals" that cause developer frustration and waste time. A study comparing five Python mutation tools found mutmut "inconclusive due to incomplete mutation results". Google runs mutation on code changes during review to make it feasible at scale — [search summary of arXiv 2601.19088 and Google ICST'18 papers](https://arxiv.org/html/2601.19088v1); [Petrović et al. industrial mutation ICST 2018](https://people.cs.umass.edu/~rjust/publ/industrial_mutation_icst_2018.pdf)
- **Praised or marketed features**: mutmut ("ease of use", browse TUI, incremental, apply-to-disk) — [PyPI](https://pypi.org/project/mutmut/); mutation.py ("`mutation replay` is a guided workflow, not a report") — [PyPI](https://pypi.org/project/mutation/); pytest-gremlins ("Zero configuration to start. Just add `--gremlins`") — [README](https://github.com/mikelane/pytest-gremlins); irradiate (`--diff`, `--fail-under`, GitHub annotations) — [PyPI](https://pypi.org/project/irradiate/); cargo-mutants (quick start is just `cargo mutants`) — [GH](https://github.com/sourcefrog/cargo-mutants)

### Inferences
- The design should treat noise control as first class: pragmas, operator exclusion, type-check filter and string-mutation suppression (mutmut #175). Explanations are an unmet request (mutmut #444), so test-reducer's "explain why" is directly validated by user demand.
- A pytest-plugin entry point plus a CLI with an interactive or guided review mode (browse- or replay-style) matches what users praise.

### Gaps
- No HN or Reddit threads were retrieved (hn.algolia.com was blocked and search returned only academic sources). Community sentiment is inferred from GitHub issues only.
- Exact 👍 counts per issue were not visible.

---

## Q8. Pitfalls: import hooks vs. rewriting files vs. schemata/switching

### Takeaway
There are three families. (1) Rewrite source on disk per mutant (mutmut v2, cosmic-ray local): simple, but risky ("in-place" confusion) and slow. (2) Import-hook or bytecode/`__pycache__` injection (mutatest, pytest-leela, pytest-bit-mutant): no source edits, but fragile with caching and import order. (3) Schemata/switching, with all mutants compiled in once and one activated at runtime (mutmut v3 in a `mutants/` copy, StrykerJS 4+, pytest-gremlins, irradiate): fastest and enables fork-per-mutant from a warm process, but it brings fork-safety problems, state leakage, "static" mutants that can't be switched, and limits on code outside functions.

### Cited Findings
- mutmut v2 rewrote files in place. Issue #120, "Make it clearer that mutation happens in-place", is among the most-reacted issues — [mutmut issues](https://github.com/boxed/mutmut/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc). v3 copies source to `mutants/` and mutates the copy, so the original source is untouched unless you `mutmut apply` — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst); [PyPI](https://pypi.org/project/mutmut/)
- v3's function-level trampolines mean code outside functions is not mutated ("try using mutmut 2, which has a different execution model") — [PyPI](https://pypi.org/project/mutmut/). irradiate notes that decorated functions other than property, classmethod and staticmethod "are currently skipped; a source-patching fallback is planned" — [irradiate PyPI](https://pypi.org/project/irradiate/)
- Fork pitfalls: test setups that are not fork-safe "can hang, segfault, or report nonsense". macOS setproctitle segfaults after fork. Native extensions may not survive re-imports. The mitigation is forkserver or spawn — [mutmut PyPI](https://pypi.org/project/mutmut/); [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst). irradiate adds `--verify-survivors` to catch "false negatives from warm-session state leakage" — [irradiate PyPI](https://pypi.org/project/irradiate/)
- Switching in StrykerJS builds once instead of copying the source per mutant. Static mutants (those executed at module load) cannot be switched per test and may be reported as Ignored. Type-invalid mutants become CompileError and are excluded from the score — [Stryker 4 announcement (snippet)](https://stryker-mutator.io/blog/announcing-stryker-4-mutation-switching); [static mutants](https://stryker-mutator.io/docs/mutation-testing-elements/static-mutants); [mutant states](https://github.com/stryker-mutator/mutation-testing-elements/blob/master/docs/mutant-states-and-metrics.md)
- `__pycache__` or import-time injection: mutatest claims "No source code modification, only the `__pycache__` is changed" and required Python 3.7 "due to the `importlib` internal references for manipulating cache" — [mutatest PyPI](https://pypi.org/project/mutatest/). pytest-leela: "import hooks apply changes without editing source files" — [PyPI](https://pypi.org/pypi/pytest-leela/json)
- Copy-per-trial (maximum isolation, slowest): pytest-deduplicate runs each mutant/test trial "in a fresh copy and process", repeats it at least twice, and excludes caches and venvs from copies. Tests depending on excluded files, editable installs or a different cwd "may have inconclusive baselines" — [pytest-deduplicate PyPI](https://pypi.org/project/pytest-deduplicate/)
- Baseline correctness: mutmut runs a clean run (all mutants off) and a "forced-fail" check (every mutant raises, so at least one test should fail) before mutation testing — [ARCHITECTURE.rst](https://github.com/boxed/mutmut/blob/main/ARCHITECTURE.rst). StrykerJS #1996, "Stryker run succeeds when the initial test run fails", was a highly-reacted bug — [issues](https://github.com/stryker-mutator/stryker-js/issues?q=is%3Aissue%20sort%3Areactions-%2B1-desc)

### Inferences
- For a redundancy tool, a **complete and trustworthy kill matrix** matters more than throughput. Switching with a fresh process (or forkserver) per mutant, running *all* reaching tests (no bail), and rerunning per-cell disagreements (as gremlins `--confirm-kills` and pytest-deduplicate repeats do) gives per-test attribution that is robust to state leakage and flakiness. Running each (mutant, test) cell in isolation is the most reliable but costs the most. A hybrid would run all reaching tests for a mutant in one forked worker, then re-verify only the "decisive" cells (unique kills, subsumption witnesses) in isolation.
- Writing mutants to a separate `mutants/` copy (as v3 does) avoids the v2 "in-place" pitfall and plays well with git. Import hooks are attractive for a pytest plugin but are fragile with editable installs, `__pycache__` and import order. That last point is inferred from mutatest's importlib-version coupling, not from a documented failure report.
- Test order dependence matters: tests that only pass when run after others will look like "killers" or "redundant" depending on order. Isolation or shuffle checks, as in pytest-deduplicate, should gate any reduction recommendation.

### Gaps
- No primary-source failure reports for import-hook approaches in Python (for example, conflicts with pytest's assertion rewriting) were retrieved.
- I could not read mutmut 2 vs 3 changelog details or the trampoline source directly.
