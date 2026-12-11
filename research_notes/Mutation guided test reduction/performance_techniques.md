# Mutation Testing Performance Techniques for a Full Test-by-Mutant Kill Matrix (Python/pytest)

Research-process note: arxiv.org, ar5iv.arxiv.org, mutmut.readthedocs.io and userweb.cs.txstate.edu were not reachable from this session (DNS blocked), so several paper figures below come from search-result abstracts or citing papers, not the full text. This is flagged item by item. The mutmut README on GitHub (github.com/boxed/mutmut) was read in full and is the primary source for mutmut 3 behaviour.

## 1. Execution architecture: mutant schemata, mutation switching, split-stream and fork-based execution, in-process vs subprocess (incl. mutmut 3 trampolines)

### Takeaway
To get a full kill matrix cheaply, compile or instrument once (schemata or mutation switching), import pytest and collect tests once, then fork one child per mutant from that warmed-up parent. mutmut 3 already does exactly this for Python. All of these techniques are exact: they change how mutants are run, not what gets measured, so they keep full kill-matrix accuracy. Split-stream execution and equivalence-modulo-state forking give further speedups (2.56x on top of split-stream, 2x-30x in a C prototype). They need forking in the middle of a test, though, and no Python tool does this.

### Cited Findings
- **Mutant schemata (Untch, Offutt, Harrold 1993).** All mutants are encoded into one "metaprogram". It is compiled once with the standard compiler and runs "at speeds substantially higher than achieved by previous approaches." Published in ISSTA '93 / ACM SIGSOFT SEN 18(3), pp. 139-148. — [bibtex record](https://bibtex.github.io/ISSTA-1993-UntchOH.html); [cs.unm.edu ref](https://cs.unm.edu/~eschulte/dissertation/refs/untch1993mutation)
- **Choosing the active mutant.** With schemata, all mutants are injected at once and the project is compiled once. At test time a flag selects which mutant is active. — [Vercammen et al., arXiv 2210.17215 (search abstract)](https://www.arxiv.org/pdf/2210.17215)
- **Stryker "mutation switching".** This is Stryker's name for schemata, added in Stryker 4. All mutants go into the code at once, so the project is transpiled or bundled only once. Stryker says the gain can be "dramatic" depending on the project, but gives no controlled benchmark. — [Stryker 4 announcement](https://stryker-mutator.io/blog/announcing-stryker-4-mutation-switching); [Stryker blog: mutation switching](https://stryker-mutator.io/blog/mutation-switching/)
- **Split-stream execution.** One process runs the original program and forks a new process when it reaches a mutated statement, so the shared prefix of each test runs only once. — [Faster Mutation Analysis via Equivalence Modulo States, arXiv 1702.06689](https://ar5iv.labs.arxiv.org/html/1702.06689)
- **AccMut / equivalence modulo states (ISSTA 2017).** It forks only when a mutant reaches a new, distinct state. Reported speedups are 2.56x on average over split-stream and 8.95x over mutant schemata. (A search summary noted that the 2.56x figure is attributed inconsistently across pages, so check the paper before quoting it.) — [ISSTA17 slides](https://xiongyingfei.github.io/papers/ISSTA17-slides.pdf); [arXiv 1702.06689](https://ar5iv.labs.arxiv.org/html/1702.06689)
- **Vercammen et al. (Clang-based C tool).** Combining mutant schemata with split-stream-style forking gave speedups of 2x to 30x in a proof-of-concept tool. — [arXiv 2210.17215](https://ar5iv.labs.arxiv.org/html/2210.17215)
- **mutmut 3 default `process_isolation = "fork"`.** "Mutmut's main process imports pytest and runs your test suite to collect stats, then forks one child per mutant." Children inherit any state that test setup left in the parent, so the README warns about fork-unsafe resources. — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut `forkserver` mode.** The main process never imports pytest or `conftest.py`. A dedicated fork server imports them once and forks a worker per mutant, so "every worker starts from the same predictable state". The README says it "is not slower than `fork` in the normal case". — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut `spawn` mode.** This is the default on Windows, which has no `fork`. Each mutant gets a fresh process and "Nothing is inherited". The README calls it "the slowest strategy". mutmut "starts the next worker ahead of time" to hide startup cost. Under `spawn`, a mutant is stopped by wall-clock time only, with no CPU-time limit. — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut trampolines.** mutmut 3 switches mutants by adding helper names to modules and classes, such as `x_foo__mutmut_orig`, `xǁMyClassǁmethod__mutmut_1` and `mutants_x_foo__mutmut`. A function-level trampoline dispatches to the original or to the mutated copy. `# pragma: no mutate block` stops the trampoline from being generated. The README does not describe the dispatch mechanism further. — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut speed claims.** These are qualitative only: "Parallel and fast execution", "fork is fast and needs no configuration", and a lower `max_stack_depth` "will increase mutation speed". The README gives no benchmark numbers. — [mutmut README](https://github.com/boxed/mutmut)

### Inferences
- For a Python tool, the practical form of schemata is function-level trampolines, as in mutmut: every function is rewritten once into an original and N mutant variants plus a dispatcher that reads the active mutant id. Combined with fork-after-collection, this removes the biggest Python-specific cost, which is pytest startup, import and collection (often seconds) per mutant. Mutant-specific work is then only the tests that cover the mutant.
- These techniques give the same kill outcomes as running each mutant separately. The exceptions are state leaking from the parent through fork, and mutants in import-time or module-level code, which a trampoline cannot switch after import. Both are correctness risks for the kill matrix, not deliberate approximations.
- Full kill matrix with fork: the efficient layout is one fork per mutant, with the child running all covering tests in one pytest session and recording a pass/fail per test (no `-x`/fail-fast). Forking once per (mutant, test) pair would give more isolation but multiply the fork and fixture-setup cost. Session- and module-scoped fixtures created in the parent are shared copy-on-write.
- Split-stream and AccMut-style forking in the middle of a test would need interpreter-level hooks such as `sys.monitoring` line events to fork at the mutated line. Each forked child would still produce a per-test outcome, so the method stays exact. I found no Python implementation, and the engineering risk is high.

### Gaps
- I found no published benchmark of mutmut 3 fork vs spawn vs mutmut 2 (subprocess per mutant). No blog post by Anders Hovmöller on mutmut 3 showed up in search.
- I did not find the Mull documentation or papers on fork-based execution (blocked hosts or no hits), so the Mull fork design and its numbers are unverified.
- No source quantified pytest startup and collection cost per process. This is my inference from general experience and needs measuring on target projects.

## 2. Per-test coverage for test selection, test prioritization, and the cost of a FULL kill matrix (PIT fullMutationMatrix)

### Takeaway
Per-test coverage selection is the most valuable technique that keeps full-matrix accuracy. A test that never executes the mutated code cannot kill the mutant, so skipping it loses nothing, provided coverage is complete and stable. Test prioritization and "first-kill" early exit save a lot only when you need the first killer. A full kill matrix gives up that saving: PIT's full-matrix mode was measured 4.3x slower than normal PIT on one subject. FaMT-style test reduction (running only tests likely to kill) is approximate and breaks the matrix.

### Cited Findings
- **Stryker `coverageAnalysis: "perTest"`.** Stryker measures coverage per test and runs only the tests that cover a given mutant. Stryker reports "typically 40% to 60%" improvement (blog claim, not a controlled benchmark). — [Stryker 4 beta announcement](https://stryker-mutator.io/blog/announcing-stryker-4-beta-mutation-switching/); [TypeScript coverage analysis support](https://stryker-mutator.io/blog/typescript-coverage-analysis-support/)
- **Stryker4s.** One case went from about 40 minutes to about 40 seconds, but the post does not isolate the perTest effect. — [Stryker4s blog](https://stryker-mutator.io/blog/stryker4s-40-minutes-to-40-seconds/)
- **mutmut 3 per-test selection.** The stats run records which tests call each mutated function. On Python 3.12+ it also uses `sys.monitoring` to record which lines of each function every test executes. A mutant runs only the tests that reach the changed line, because "a test that never gets to that statement cannot notice the mutant." A mutant on a line no test runs is reported as "no tests" without running anything. — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut special cases.** Mutants in default argument values run every test that calls the function. When stats are stale (the function changed), the function's mutants get every test that calls it until stats are re-collected. Changes in helper functions are not detected, so users must delete `mutants/mutmut-stats.json` to force re-collection. Before 3.12, every test that calls the function is run. — [mutmut README](https://github.com/boxed/mutmut)
- **PIT full-matrix mode.** A PIT maintainer describes `fullMutationMatrix` as "not really supported or documented", added for academic use. It does not stop running tests once a mutant is killed, and the per-test results appear only in the XML output. — [pitusers: PIT Mutant Detection Strategy](https://groups.google.com/g/pitusers/c/gMkJewW05Bs/m/VfGsFhgSDQAJ); [pitusers: Lax or slack unit tests](https://groups.google.com/g/pitusers/c/BmtLuzdBo6Q)
- **Measured full-matrix cost.** On Defects4J Lang 10, normal PIT was 4.3x faster than PIT with the full kill matrix option. Full matrices still finished in workable time: up to 38 minutes for Time and up to 74 seconds for Cli. These figures are from a search summary of the paper, not verified in the full text. — [Learning Test-Mutant Relationship for Accurate Fault Localisation, arXiv 2306.02319](https://arxiv.org/pdf/2306.02319)
- **Known PIT bug.** A 2024 thread reports that the `mutation.xml` written by FullMutationMatrix is wrong when combined with the incremental (history) flag. — [pitusers: FullMutationMatrix with incremental](https://groups.google.com/g/pitusers/c/TWUasVV6nKo)
- **FaMT (Zhang, Marinov, Khurshid, ISSTA 2013).** FaMT reorders tests per mutant so the mutant is killed earlier. Prioritization cut executions for killed mutants by up to 47.52% compared with random ordering. FaMT's reduction step runs only tests with a high likelihood of killing, which is approximate and can under-estimate the mutation score. — [FaMT paper (UT Dallas PDF)](https://personal.utdallas.edu/~lxz144130/publications/issta2013a.pdf); [Illinois experts page](https://experts.illinois.edu/en/publications/faster-mutation-testing-inspired-by-test-prioritization-and-reduc/)
- **Just, Kapfhammer, Schweiggert (ISSRE 2012).** Non-redundant mutation operators plus test-suite prioritization reduce total mutation-analysis cost by as much as 65% further. — [Just et al. 2012 abstract](https://homes.cs.washington.edu/~rjust/publ/JustKS2012b-abstract.html); [PDF](https://homes.cs.washington.edu/~rjust/publ/mutation_test_prio_issre_2012.pdf)

### Inferences
- For the full matrix, the work per mutant is the sum of the run times of every test that covers it. Ordering tests does not change this total; it only matters if you stop at the first kill. So prioritization (fastest first, most-likely-to-kill first) helps only for:
  - (a) an optional quick first-kill pass that gives an early mutation score;
  - (b) the timeout budget, where running short tests first means a timeout loses less information.
- Cost model to plan with: full-matrix cost ≈ Σ over mutants of Σ over covering tests of test time. First-kill cost is much lower when killers are found early. The PIT 4.3x figure is one data point for that gap. For test-suite reduction this cost cannot be avoided, but per-test coverage keeps the inner sum small.
- The selection must be sound (an over-approximation of the covering tests). Possible sources of missed tests:
  - stale coverage;
  - mutants in import-time or module-level code;
  - mutants in default arguments or decorators, which are evaluated at definition time;
  - code run in subprocesses or threads that the tracer does not see;
  - nondeterministic coverage (see Section 5).
  
  When in doubt, the tool should fall back to function-level or all-tests selection, as mutmut does.
- Coverage granularity trade-off: line-level selection (mutmut on 3.12+) runs fewer tests than function-level selection, with the same soundness if line coverage is complete.

### Gaps
- No controlled benchmark separates the perTest gain for Python tools. Stryker's 40-60% figure is a vendor claim.
- I could not confirm the exact experimental setup behind the 4.3x figure because arxiv.org was blocked.

## 3. Reducing the mutant set: selective mutation, sufficient operators, random sampling, one mutant per line, deletion-only operators, extreme mutation

### Takeaway
These techniques shrink the rows of the matrix (fewer mutants), not the work per mutant. The matrix for the mutants you keep is still exact, but a test suite reduced against a subset of mutants can drop tests whose only unique kills were among the removed mutants. Treat them as a cost-quality knob, not a free speedup. The published guarantees concern how well the mutation score or test adequacy is preserved, not how well per-test kill sets are preserved. Random sampling is a strong baseline: it is as good as or better than operator selection, about 1,000 mutants give about ±2% error on the score, and 5% sampling on top of operator selection gives about 15x speedup. Deletion-only operators (SDL) cut mutants by about 80% at a cost of about 8 points of full-operator score.

### Cited Findings
- **Offutt et al. 1996 (sufficient operators).** Compared 22 Mothra operators (one slide deck says 21) against four subsets. The often-quoted "5 operators, 99.5%" figure could not be confirmed from the sources reached. — [Siami Namin slides summarising related work](https://www.depts.ttu.edu/cs/research/avesta/documents/papers/mutation2006/Issre_Slides.pdf)
- **Siami Namin, Andrews, Murdoch (ICSE 2008, pp. 351-360).** A statistical procedure (with a linear model) identifies a sufficient operator subset that predicts full mutation adequacy with high accuracy. It started from 28 C operators (Proteum). — [ICSE08 PDF](https://www.depts.ttu.edu/cs/research/avesta/documents/papers/ICSE2008/SiamiNaminAndrewsMurdoch_ICSE08.pdf); [dblp](https://dblp.uni-trier.de/rec/conf/icse/NaminAM08.html)
- **Zhang L., Hou, Hu, Xie, Mei (ICSE 2010).** Operator-based selection is not superior to random mutant selection; random selection was competitive or better on effectiveness and stability. — [zhang-icse10.pdf](https://personal.utdallas.edu/~lxz144130/cs6301-readings/zhang-icse10.pdf)
- **Zhang L., Gligoric, Marinov, Khurshid (ASE 2013), "Operator-based and random mutant selection: better together".** Randomly sampling only 5% of operator-selected mutants still gives precise results and cuts average mutation-testing time to 6.54% of the original. — [abstract](https://users.ece.utexas.edu/~gligoric/papers/abstracts/ZhangETAL13BetterTogether.txt); [bibtex](https://bibtex.github.io/ASE-2013-ZhangGMK.html)
- **Gopinath, Alipour, Ahmed, Jensen, Groce (ISSRE 2015).** A small constant random sample gives results statistically similar to full analysis, independent of program size. About 1,000 mutants gave about ±2% absolute error on the mutation score. — [paper PDF](https://www.cefns.nau.edu/~adg326/issre15.pdf); [UCI summary](https://ics.uci.edu/~iftekha/publication/how-hard-does-mutation-analysis-have-to-be-anyway)
- **Gopinath et al., "Mutation Reduction Strategies Considered Harmful" (IEEE Trans. Reliability 2017).** Many reduction strategies have negligible advantage over random sampling and often do worse. — [NAU experts page](https://experts.nau.edu/en/publications/mutation-reduction-strategies-considered-harmful/)
- **Deng, Offutt, Li (ICST 2013), statement deletion (SDL).** This is secondhand via citing papers. Test suites that are 100% SDL-adequate scored on average 92% on the full operator set, with 81% fewer mutants. Another citing paper says about 80% fewer mutants for a score close to Offutt's E-selective set. — [bibtex](https://bibtex.github.io/ICST-2013-DengOL.html); [citing paper (White Rose)](https://eprints.whiterose.ac.uk/216881/1/paper.pdf)
- **Google (Petrović and Ivanković, ICSE-SEIP 2018; Petrović et al., TSE 2021).** Mutation runs only on changed code during code review, generating only a single mutant per line. The 2018 system was used by 6,000 engineers and covered about 30% of diffs. — [State of Mutation Testing at Google](https://research.google/pubs/state-of-mutation-testing-at-google/); [Practical Mutation Testing at Scale (TSE 2021)](https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf); [PDF of 2018 paper](https://web.eecs.umich.edu/~weimerw/2022-481W/readings/mutation-google.pdf)
- **Descartes / extreme mutation (PIT engine).** Descartes replaces a whole method body with a trivial return, or removes the body, to find "pseudo-tested methods". These are methods whose behaviour can be removed entirely without any covering test failing. It skips trivial getters and setters, empty void methods and constant-returning methods. — [pitest-descartes README](https://github.com/stamp-project/pitest-descartes); [Descartes tool paper arXiv 1811.03045](https://www.arxiv.org/pdf/1811.03045)
- **Limits of method-level detection.** A statement-level study found that 48% of weakly tested ("pseudo-tested") statements lie outside pseudo-tested methods. — [White Rose paper](https://eprints.whiterose.ac.uk/216881/1/paper.pdf)

### Inferences
- For test reduction, the matrix's purpose is to decide which tests are redundant. Fewer mutants make more tests look redundant, and the reduced suite looks safer than it is. Sampling results (Gopinath, Zhang 2013) guarantee the aggregate score, not the uniqueness of each test's kills. So:
  - Sampling and selective operators are acceptable as an explicit "budget" mode. The tool should report that the reduction was computed against a sample.
  - The final reduction should be validated: re-run only the dropped tests' covered mutants, or the full mutant set restricted to code the dropped tests cover, against the reduced suite. This checks that no exclusively-killed mutant was lost.
- Extreme mutation (one mutant per function body) or SDL is a cheap first pass. A test that kills no body-removal mutant in any function it covers is a strong candidate for removal or a sign of a weak test. Fine-grained operators can then be focused on functions where tests overlap.
- One mutant per line (Google) is a reasonable middle ground for large codebases. It keeps line-level discrimination between tests while bounding the mutant count to the number of covered lines.

### Gaps
- No source found evaluates how operator selection or sampling affects test-suite reduction or minimization (as opposed to mutation score). This is a real research gap and should be stated as such.
- Offutt 1996's exact operator counts and the 99.5% figure are not verified. The Descartes vs Gregor timing and mutant-count table (Table 2 in arXiv 1811.03045) could not be retrieved.
- I found no source for the term "arid nodes" (Google's filtering of uninteresting mutants) in the search results.

## 4. Predictive mutation testing, weak mutation, incremental/regression mutation testing, caching, diff-based mutation

### Takeaway
Incremental reuse is exact if invalidation is sound, and it is the biggest win in CI after the first run. Examples are ReMT, mutmut's function-hash invalidation, and PIT history files. Key the cache on (mutant source, transitive code the tests depend on, test source, environment). Predictive mutation testing (PMT) reports 15x-151x speedups but replaces executed outcomes with predictions, and later work shows about 33% misclassification on (mutant, test-suite) pairs. Weak mutation is likewise an approximation. Both break the kill matrix for reduction purposes and are at most usable as a prioritization signal.

### Cited Findings
- **PMT (Zhang J. et al., ISSTA 2016, pp. 342-353).** It predicts whether a mutant is killed or survives without running it. The journal version reports efficiency gains of 15.2x to 151.4x "while incurring only a small accuracy loss", with AUC above 0.80 for most projects. — [TSE version (UCL)](https://discovery-pp.ucl.ac.uk/id/eprint/10051793/1/bare_adv.pdf); [researchr bibtex](https://researchr.org/publication/ZhangWZHZCZ16/bibtex)
- **Later critiques of PMT.** It "falls short of practical utility in terms of actual F1 or accuracy". Existing PMT approaches misclassify 33% of detection outcomes on randomly sampled mutant-test suite pairs. Predictive performance drops significantly once unreached mutants are removed (Aghamohammadi et al., as cited by WITNESS 2025). — [Contextual PMT, arXiv 2309.02389](https://ar5iv.labs.arxiv.org/html/2309.02389); [WITNESS, arXiv 2511.11999](https://arxiv.org/pdf/2511.11999)
- **ReMT (Zhang L., Marinov, Zhang L., Khurshid, ISSTA 2012, pp. 331-341).** It reuses mutation results from the previous version and re-runs only the tests affected by the latest change to update the kill matrix, using dangerous-edge reachability (CFL reachability). It "substantially reduce[s] the costs of mutation testing on evolving systems"; exact factors were not retrieved. It only works for evolving code and needs old results. — [ReMT PDF](https://userweb.cs.txstate.edu/~rp31/papersSSE/regrMuteTest.pdf); [FaMT paper's related work](https://personal.utdallas.edu/~lxz144130/publications/issta2013a.pdf); [Zhang dissertation 2014](https://repositories.lib.utexas.edu/bitstream/2152/25055/1/ZHANG-DISSERTATION-2014.pdf)
- **mutmut incremental behaviour.** Results persist in `mutants/`. Only mutants in functions whose source changed are re-tested. Test-file edits re-run the affected functions' mutants. Non-Python changes are detected via git, or via a fixed list of build files without git, and `on_dependency_change` can be `warn`, `rerun` or `ignore`. Helper-function changes are not detected. — [mutmut README](https://github.com/boxed/mutmut)
- **PIT history files with full matrix.** Combining `fullMutationMatrix` with incremental history produced a broken `mutation.xml` in a 2024 report, so incremental full-matrix support in PIT is not reliable. — [pitusers thread](https://groups.google.com/g/pitusers/c/TWUasVV6nKo)
- **Google diff-based mutation.** Only changed code is mutated during code review. — [Practical Mutation Testing at Scale](https://homes.cs.washington.edu/~rjust/publ/practical_mutation_testing_tse_2021.pdf)

### Inferences
- **Sound cache key for one matrix cell (mutant m, test t).** It should include:
  - a hash of the mutated function's source plus the mutation id;
  - hashes of all code executed by t, which the per-test coverage already gives;
  - a hash of t's source and its fixtures (conftest chain);
  - the dependency lockfile and Python version.

  mutmut's per-function hash misses helper changes, which is exactly the unsoundness ReMT's reachability analysis addresses. Keying on t's covered set closes that gap cheaply.
- Diff-based mutation (only changed lines) is useful for CI checks of "did this PR add redundant tests". It does not produce a whole-suite reduction, which needs the matrix over the whole program.
- **Weak mutation.** It checks state infection right after the mutated expression instead of test failure. It is not in the gathered sources, but it measures something different from "test fails", so it cannot directly feed reduction based on test pass/fail.

### Gaps
- Exact ReMT speedups are not retrieved (PDF host blocked).
- No weak-mutation source was collected; Python weak-mutation tooling is unknown.
- Stryker incremental mode docs were not fetched.

## 5. Timeouts, infinite loops and flaky tests

### Takeaway
Timeouts must be calibrated per test, using clean-run durations. mutmut uses `(baseline + 1.0s) * 15` by default. In a full matrix a timeout should be recorded per (mutant, test) cell as "killed-by-timeout" (or a separate status), not as "the mutant is killed, stop". Flaky tests are a first-order threat to matrix accuracy: Shi et al. measured about 5 percentage points of mutation-score variation between repeated runs. Their rerun-based mitigation (including collecting stable coverage) cut "unknown" mutants by 79.4%.

### Cited Findings
- **mutmut timeout formula.** "(duration_of_original_tests + timeout_constant) * timeout_multiplier seconds", with defaults 1.0 and 15.0. The README marks these as unstable and subject to change in minor versions. Under `spawn`, only wall-clock limits are enforced (no CPU-time limit). — [mutmut README](https://github.com/boxed/mutmut)
- **mutmut `break` mutations.** mutmut lets users disable `break`→`continue` mutations because such a mutant "is slower" (likely loop-heavy or non-terminating). — [mutmut README](https://github.com/boxed/mutmut)
- **Shi, Bell, Marinov (ISSTA 2019), "Mitigating the Effects of Flaky Tests on Mutation Testing".** Flaky tests break mutation testing's determinism assumption. Mutation scores varied by about 5 percentage points on average between repeated runs. The mitigation is mainly rerunning tests, including collecting stable per-test coverage. It was implemented by modifying PIT and evaluated on 30 projects, where it reduced "unknown" (flaky) mutants by 79.4%. — [NSF PAR record](https://par.nsf.gov/biblio/10104340); [ISSTA 2019 page](https://conf.researchr.org/details/issta-2019/issta-2019-Technical-Papers/9/Mitigating-the-Effects-of-Flaky-Tests-on-Mutation-Testing); [dataset/tool on figshare](https://figshare.com/articles/Mitigating_the_Effects_of_Flaky_Tests_on_Mutation_Testing_Dataset_and_Tool_/8226332)
- **FlakiMe.** Studies the impact of laboratory-controlled flakiness on mutation testing and program repair. — [FlakiMe, arXiv 1912.03197](https://arxiv.org/pdf/1912.03197)

### Inferences
- For reduction, a flaky "kill" can make a test look uniquely necessary, or a flaky coverage gap can make it look redundant. Recommended handling:
  - Run the clean suite several times and quarantine tests that fail or vary.
  - Collect coverage on at least two runs and take the union, which keeps selection sound.
  - Re-run a killing test on the original program (or re-run the cell) before accepting a unique kill.
  - Mark cells "unknown" rather than forcing a binary value.
- Timeout kills are legitimate kills (the mutant changed behaviour), but they dominate wall-clock time. Running each mutant's covering tests shortest-first and capping each test at k × its baseline limits the damage.
- Under fork, enforce timeouts in the parent with `SIGKILL` on the child. A per-test watchdog inside the child (for example `faulthandler`/`signal.alarm`) can record which test hung so the other tests' cells are still filled.

### Gaps
- I found no source that documents how PIT or Stryker record timeouts in full-matrix mode.
- cargo-mutants' timeout heuristics were not retrieved.

## 6. Python specifics: pytest startup and collection cost, sys.monitoring (PEP 669) coverage, coverage.py dynamic contexts, pytest-xdist

### Takeaway
On Python 3.12+, `sys.monitoring` makes per-test line coverage cheap. coverage.py's sysmon core is about 5% overhead for line coverage (maintainer estimate), and mutmut 3 already uses `sys.monitoring` for per-test line selection. Before 3.12, `settrace`-based coverage is much slower, and on 3.12 without sysmon it got about 2x slower in one report. pytest-xdist fits naturally into the one-time stats and clean runs. Mutant execution parallelism is best done by forking N children from the warm parent rather than running xdist inside each mutant.

### Cited Findings
- **coverage.py sysmon core.** Available since 7.4.0 via `COVERAGE_CORE=sysmon`. The maintainer estimates line-coverage overhead at about 5% ("your timings might be different"). The mechanism: once a line has reported execution, its event is disabled and it runs at full speed afterwards. — [Ned Batchelder, Coverage.py with sys.monitoring](https://nedbatchelder.com/blog/202312/coveragepy_with_sysmonitoring.html)
- **Branch coverage under sys.monitoring.** Branch support arrived later (2025) and gets smaller gains than statement coverage. — [Faster branch coverage measurement](https://nedbatchelder.com/blog/202503/faster_branch_coverage_measurement); [How coverage.py works](https://coverage.readthedocs.io/en/7.13.5/howitworks.html)
- **Python 3.12 without sysmon.** One CI report: 3.12 builds took "nearly twice as long" as 3.8-3.11 with the default tracer. Users confirmed `COVERAGE_CORE=sysmon` fixes it. — [coveragepy issue #1665](https://github.com/nedbat/coveragepy/issues/1665)
- **Python 3.14 default.** The sysmon core is used by default on 3.14 (stated in a pytango MR; not verified in the coverage.py changelog). — [pytango MR 872](https://gitlab.com/tango-controls/pytango/-/merge_requests/872)
- **PEP 669 spec.** — [PEP 669](https://peps.python.org/pep-0669/)
- **SlipCover.** A "near zero-overhead" Python coverage tool. — [SlipCover arXiv 2305.02886](https://ar5iv.labs.arxiv.org/html/2305.02886); [GitHub](https://github.com/plasma-umass/slipcover/)
- **mutmut 3 per-test data.** Uses `sys.monitoring` on 3.12+ to record per-test, per-line execution inside functions. Under pytest-xdist, "each worker records its tests and returns them to mutmut". The clean run and the stats run take separate pytest arguments (`pytest_add_cli_args_clean_run`, `pytest_add_cli_args_stats_run`). — [mutmut README](https://github.com/boxed/mutmut)

### Inferences
- **Recommended architecture for the tool**, combining the cited techniques. All of these are exact except the optional sampling in step 4:
  1. **Clean run** (xdist allowed): verify a green suite, record per-test durations, repeat to detect flaky tests.
  2. **Stats run** (xdist allowed): a `sys.monitoring` LINE (or coverage.py sysmon with dynamic contexts per test) builds a map from test to covered lines. Lighter than full coverage.py contexts: record only (file, line) pairs inside mutated functions, and disable each event after its first hit per test by resetting with `sys.monitoring.restart_events()` between tests.
  3. **Instrumentation:** rewrite each function into trampolined schemata once (libcst, as mutmut does).
  4. **Mutant execution:** a fork server imports pytest, conftest and collects once. Fork per mutant, set the active mutant id, and run exactly the covering tests in a single in-process `pytest.main`-like session (or the Session API on pre-collected items), with no fail-fast. Record per-test outcome. Parent enforces a per-mutant wall-clock budget and the child a per-test budget. Parallelism comes from N concurrent forks.
  5. **Cache:** per-cell results keyed by content hashes (Section 4).
  6. **Optional budget modes**, flagged as approximate: operator subsets, random sample of about 1,000 mutants, one mutant per line, extreme or SDL first pass.
- **Coverage.py dynamic contexts** (`dynamic_context = test_function`, or pytest-cov `--cov-context=test`) give a test-to-lines map in SQLite. It is convenient but heavier than a purpose-built `sys.monitoring` collector. On < 3.12 it is the main portable option, with `settrace` overhead.
- **xdist inside a mutant child** is usually counterproductive. Its workers would have to re-import and re-collect, losing the fork advantage. Parallelize across mutants instead.

### Gaps
- No independent benchmark of pytest import and collection cost per process, or of `sys.monitoring` overhead in a per-test, context-switching collector (as opposed to whole-run coverage).
- coverage.py dynamic-context overhead numbers were not found.
- Interactions between pytest fixture scopes (session-scoped DB fixtures, etc.) and fork-based mutant isolation are only covered by mutmut's general warning about fork-unsafe resources.
