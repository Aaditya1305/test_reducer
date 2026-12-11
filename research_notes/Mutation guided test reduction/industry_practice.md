# Industry Practice of Mutation Testing at Scale: Lessons for a Mutation-Guided pytest Test-Reduction Tool

> Method note: In this session, WebFetch could not resolve arxiv.org, research.google, homes.cs.washington.edu or engineering.fb.com. Every finding below therefore comes from search-engine extracts of the primary papers and pages, plus a few secondary summaries, which are marked as such. Numbers that only appeared in secondary summaries are labeled "(secondary)". The report writer should check per-operator tables and exact wording against the full PDFs if those hosts become reachable.

## Google: how mutation testing was made actionable (diff-based, arid nodes, code-review surfacing, usefulness ratings)

### Takeaway
Google made mutation testing work at 2-billion-LOC scale by changing what was mutated and how results were reported, not by making a full mutation run faster. It mutates only lines changed in a code review that have test coverage. It makes at most one mutant per line and caps how many it shows per file. Mutants in "arid" (uninteresting) AST nodes are suppressed before generation. The surviving mutants appear as code-review findings with "Please fix" and "Not useful" buttons. That feedback is used to tune suppression rules, and it raised the share of mutants developers rated productive from roughly 15% at the start to more than 80%.

### Cited Findings
- **Publication lineage.**
  - Petrović & Ivanković, "State of Mutation Testing at Google," ICSE-SEIP 2018, pp. 163–171, DOI 10.1145/3183519.3183521 — [ACM DL](https://dl.acm.org/doi/10.1145/3183519.3183521); [Google PDF](https://research.google.com/pubs/archive/46584.pdf)
  - Ivanković, Petrović, Just, Fraser, "An Industrial Application of Mutation Testing: Lessons, Challenges, and Research Directions," ICST workshops 2018 — [PDF](https://homes.cs.washington.edu/~rjust/publ/industrial_mutation_icst_2018.pdf)
  - Petrović, Ivanković, Fraser, Just, "Practical Mutation Testing at Scale: A view from Google," IEEE TSE 2021 (arXiv 2102.11378) — [arXiv](https://arxiv.org/abs/2102.11378v1); [IEEE](https://ieeexplore.ieee.org/document/9524503)
  - Petrović, Ivanković, Just, "Does mutation testing improve testing practices?," ICSE 2021 (arXiv 2103.07189) — [arXiv](https://arxiv.org/html/2103.07189v1)
  - "Long Term Effects of Mutation Testing" also exists as a Google publication; its contents were not retrieved — [Google Research](https://research.google/pubs/long-term-effects-of-mutation-testing/)
- **Scale context.**
  - Google's codebase is about 2 billion LOC, with more than 500 million test executions per day. The authors say this "rendered the traditional approach to mutation testing infeasible." — [arXiv 2102.11378](https://arxiv.org/abs/2102.11378v1)
  - The TSE evaluation covers almost 17 million generated mutants. — [arXiv 2102.11378](https://arxiv.org/abs/2102.11378v1)
- **Diff-based, probabilistic, coverage-gated scope (SEIP 2018).**
  - The 2018 paper describes "a diff-based probabilistic approach." It reduces the number of mutants by skipping lines without statement coverage and lines judged uninteresting ("arid lines").
  - It surfaces results during code review and studies how that affects developer attention.
  - The two versions of the abstract differ on adoption: one says 6,000 engineers use the system on all changes they author or review, the other says more than 14,000 code authors. The system processes about 30% of all diffs at Google that have statement coverage computed.
  - Source for all three points: [computer.org CSDL](https://www.computer.org/csdl/proceedings-article/icse-seip/2018/565901a163/1cJ0vFh1SDe); [Google PDF](https://research.google.com/pubs/archive/46584.pdf)
- **One mutant per line, capped per file.**
  - The ICSE 2021 paper says Google's system generates only a single mutant per line and supports 10 programming languages. — [arXiv 2103.07189](https://arxiv.org/html/2103.07189v1) (via search extract)
  - A summary of the same paper says no more than seven mutants are reported per file in a changelist. — (secondary, search-engine summary of [arXiv 2103.07189](https://arxiv.org/html/2103.07189v1); not verified against the full text)
- **The unproductive-mutant problem.** Developers at Google initially classified 85% of reported mutants as unproductive. An unproductive mutant is either trivially equivalent to the original, or killable but not worth a test because the test would not improve the suite. — [arXiv 2102.11378](https://arxiv.org/abs/2102.11378v1)
  - This means Google's target was "productive," not "non-equivalent." A detectable mutant can still be noise.
- **Arid-node suppression.**
  - Arid nodes are AST nodes whose mutants are unproductive. They are labeled before generation, so those mutants are never created.
  - A compound node counts as arid only if all of its children are arid.
  - Simple nodes are labeled by an "expert function" that grows over time from developer "Not useful" feedback.
  - Source for all three points: [arXiv 2102.11378](https://arxiv.org/pdf/2102.11378); [ResearchGate copy](https://www.researchgate.net/publication/354187323_Practical_Mutation_Testing_at_Scale_A_view_from_Google) (via search extracts)
  - The textbook examples of arid code, such as logging statements and similar non-functional calls, come from general knowledge of the paper. The search extracts did not confirm the exact list, so treat it as unverified. See Gaps.
- **Usefulness feedback UI and rates.**
  - Each surfaced mutant has a "Please fix" link and a "Not useful" link.
  - 82% of surfaced mutants that received feedback were labeled productive.
  - Productivity rose from 80% to 89% after the team generalized unproductive-mutant feedback into new suppression rules.
  - An earlier version of the work reported that 75% of findings with feedback were useful.
  - Source for all four points: [arXiv 2102.11378](https://arxiv.org/pdf/2102.11378); [ResearchGate](https://www.researchgate.net/publication/325731411_State_of_mutation_testing_at_google) (via search extracts)
  - One search summary described the change as a "Not useful" rate going from about 80% down to about 15%. This matches the 85%-unproductive starting point and the 80–89% productive later figures. (secondary)
- **Operator productivity.** The TSE paper compares productivity across operators (AOR, LCR, ROR, SBR, UOI) and languages. A snippet says productivity is similar across mutation operators, but the per-operator numbers were not retrievable. — [arXiv 2102.11378](https://arxiv.org/pdf/2102.11378) (via search extract)
- **Context-based operator selection.** Google picks which operator to apply at a site using historical productivity of mutants in similar syntactic contexts. — [alphaxiv summary of 2102.11378](https://www.alphaxiv.org/abs/2102.11378) (secondary)
- **Usage and overhead (ICST 2018).**
  - Usage: more than 30,000 developers, 1.9 million change sets, 4 languages.
  - Overhead: mutation testing with productive mutants "does not add a significant overhead to the software development process."
  - Reported benefits: stronger tests, more effective debugging, bug prevention, and better code quality.
  - Source for all three points: [ICST 2018 PDF](https://homes.cs.washington.edu/~rjust/publ/industrial_mutation_icst_2018.pdf) (via search extract)
  - A later citation of this work says about 400,000 mutants are evaluated per month, with a productive ratio of 80% and rising. (secondary, via search summary)
- **Does it change behavior? (ICSE 2021).**
  - Data: more than 15 million mutants and hundreds of thousands of changelists over six years.
  - Developers exposed to mutants write more tests and improve their suites so that fewer mutants survive.
  - Exposure and mutant survivability are negatively correlated (Spearman r_s = −0.50, p < .001).
  - The authors argue this makes it unlikely that developers were just writing tests to raise coverage.
  - In a retrospective study of high-priority bug fixes, mutation testing on the fault-introducing changes would have reported a live mutant coupled to the bug.
  - Source for all five points: [arXiv 2103.07189](https://arxiv.org/html/2103.07189v1); [ICSE 2021 page](https://conf.researchr.org/details/icse-2021/icse-2021-papers/70/Does-mutation-testing-improve-testing-practices-)

### Inferences
- **Scope by default to the diff and covered lines.** The tool should mutate only covered code, with a "changed lines vs. a base ref" mode as the default for CI and PR use. Whole-suite mutation should be an opt-in "audit" mode. Google's whole design comes from the fact that whole-repo mutation is infeasible and noisy.
- **Precision matters more than recall.** Google's turning point was cutting unproductive reports from about 85% to under 20%, not finding more mutants. A pytest tool should ship an arid-node filter for Python from day one, covering cases such as:
  - `logging.*` / `logger.*` calls
  - `print`
  - `__repr__` / `__str__` bodies
  - `assert` statements inside library code
  - type-only code: `TYPE_CHECKING` blocks, annotations, `typing.cast`
  - docstrings
  - timeouts, retry counts, sleeps
  - metrics and telemetry calls
  - `raise ... from` message strings
  - deprecation warnings

  The filter should be extensible through config or a plugin hook.
- **Keep reports per line and capped.** Use one mutant per line and a cap per file or per test (Google: about 7 per file). This keeps reports reviewable. For a reduction tool, the parallel is to show the "top N" surviving mutants or redundant tests rather than dumping everything.
- **Build in a feedback channel.** A "not useful" mark (for example a `# pragma: no mutate`-style annotation or an ignore file keyed on AST context) should feed future suppression. Google's productive rate improved from 80% to 89% through exactly this loop.
- **Measure success by developer rating, not kill rate.** The tool could log accept/dismiss rates for its suggestions as its own quality metric.

### Gaps
- I could not get per-operator productivity numbers or Google's exact arid-node rule list. All full-text hosts were blocked in this session.
- The exact Critique (Google's review tool) UI details could not be confirmed. Two examples: whether findings post as Tricorder analyzer comments, and the timing relative to reviewer attention.
- The compute cost per diff (wall-clock, CPU) was not found in the extracts.
- The task's "Productive coverage" paper could not be located or confirmed. A related Google study on coverage at code review (Ivanković et al., "Code coverage at Google," FSE 2019) exists in general knowledge but was not retrieved here.

## Meta/Facebook: Mutation Monkey study, TestGen-LLM, ACH, and JiTTests

### Takeaway
Meta's 2021 study found that developers agree surviving mutants reveal weak tests, but only about half act on them when shown a mutant alone. Meta's later systems (TestGen-LLM, ACH, JiTTests) switched to delivering a candidate test that already passes a strict automatic filter:
- it builds;
- it passes repeatedly (not flaky);
- it adds coverage, or kills a mutant, or catches a diff.

Engineers then accept or reject a concrete test rather than a bare mutant, and acceptance rose to about 73%.

### Cited Findings
- **Facebook Mutation Monkey (Beller et al., ICSE-SEIP 2021).**
  - Of 26 developers interviewed, all but two said the presented mutant exposed a lack of testing in principle.
  - Only about half would act by adapting or creating a test. The others gave reasons "often outside the scope of mutation testing."
  - Most developers had never heard of mutation testing.
  - More than half of the more than 15,000 generated mutants survived Facebook's unit, integration and system tests.
  - The tool learns mutation operators semi-automatically from common Java bug patterns and from changes that caused production anomalies at Facebook. This is "realistic" fault injection rather than generic operators.
  - Instrumentation records exactly which tests visited each mutated location.
  - Source for all of the above: [arXiv 2010.13464](https://arxiv.org/abs/2010.13464); [DeepAI](https://deepai.org/publication/what-it-would-take-to-use-mutation-testing-in-industry-a-study-at-facebook)
- **TestGen-LLM (Alshahwan et al., FSE 2024 industry, arXiv 2402.09171).**
  - It extends existing test classes and keeps a candidate only if it builds, passes reliably and increases coverage.
  - On Instagram Reels and Stories, 75% of generated test cases built, 57% passed reliably and 25% increased coverage.
  - It was deployed at Instagram and Facebook "test-a-thons."
  - Source for the three points above: [arXiv 2402.09171](https://arxiv.org/abs/2402.09171)
  - Across 1,979 test classes, it improved 196 (about 10%). — [Qodo blog quoting the paper](https://www.qodo.ai/blog/we-created-the-first-open-source-implementation-of-metas-testgen-llm/) (secondary)
  - A 73% engineer acceptance rate for TestGen-LLM recommendations is widely quoted. — [freeCodeCamp](https://www.freecodecamp.org/news/automated-unit-testing-with-testgen-llm-and-cover-agent/) (secondary; not confirmed in the paper extracts I saw. Do not confuse it with ACH's 73%, below.)
  - A Hacker News commenter disputed how the coverage gains were reported. — [HN](https://news.ycombinator.com/item?id=39405996) (single unverified opinion)
- **ACH: Automated Compliance Hardening (Foster, Harman et al., FSE 2025 industry, arXiv 2501.12862).**
  - Design: the LLM generates realistic, concern-specific mutants (here, privacy faults). It then generates tests that kill them.
  - Results:
    - Applied to 10,795 Android Kotlin classes, it produced 9,095 mutants and 571 privacy-hardening tests.
    - Engineers accepted 73% of ACH tests and judged 36% privacy-relevant (Messenger and WhatsApp test-a-thons).
    - The LLM equivalent-mutant detector reached precision 0.79 and recall 0.47, rising to 0.95 and 0.96 with simple preprocessing.
  - Source for design and results: [arXiv 2501.12862](https://arxiv.org/pdf/2501.12862); [Meta Engineering blog, Feb 2025](https://engineering.fb.com/2025/02/05/security/revolutionizing-software-testing-llm-powered-bug-catchers-meta-ach/)
  - The paper's framing is that because each test is guaranteed to kill a mutant, the engineer "will never see an equivalent mutant." Equivalence is filtered upstream. — [arXiv 2501.12862](https://arxiv.org/pdf/2501.12862)
  - Meta's Engineering blog (Sept 30, 2025) presents an LLM equivalence-detector agent as what makes mutation testing practical at Meta. It reports a trial from October to December 2024 across Facebook, Instagram, WhatsApp and wearables, with the same 73% and 36% figures. — [Meta Engineering blog, Sept 2025](https://engineering.fb.com/2025/09/30/security/llms-are-the-key-to-mutation-testing-and-better-compliance/) (via search extract)
- **JiTTests: Just-in-Time Catching Test Generation (arXiv 2601.22832, Jan 2026, FSE 2026).**
  - Approach:
    - The system treats the diff itself as a mutant ("dodgy diff"), or uses an intent-aware LLM.
    - It generates tests that fail on the diff but pass on the parent ("weak catches").
    - False positives are filtered by an LLM-as-judge ensemble plus deterministic rules, and the rest are ranked before escalation to engineers.
  - Reported results:
    - 74 privacy SEVs caught at diff time in H1 2026, and a 20% reduction in privacy SEVs.
    - 589 engineers engaged with findings (64% of those contacted), reporting a 60% true-positive rate.
    - Diff-aware methods produced about 4x more candidate catches than hardening tests.
  - Source for approach and results: [alphaxiv 2601.22832](https://www.alphaxiv.org/abs/2601.22832); [InfoQ, Apr 2026](https://www.infoq.com/news/2026/04/meta-jit-testing-ai-detection/); [MarkTechPost, Nov 2026](https://www.marktechpost.com/2026/11/16/meta-jittests-llm-catching-tests-privacy-bugs/) (InfoQ and MarkTechPost are secondary, and their "4x" framings differ)
- **Predictive Test Selection (Machalica et al., ICSE-SEIP 2019).**
  - The approach reduces CI test cost rather than suite size. An ML model picks which tests to run per change.
  - Results: it halved testing infrastructure cost while still reporting more than 99.9% of faulty changes, and caught more than 95% of individual test failures.
  - It runs about one-third of the tests that transitively depend on the modified code.
  - Source: [arXiv 1810.05286](https://arxiv.org/pdf/1810.05286.pdf); [Meta Engineering blog](https://engineering.fb.com/2018/11/21/developer-tools/predictive-test-selection/)

### Inferences
- **Deliver a concrete action, not raw data.** Facebook found that about half of developers acted on bare mutants. Meta later got about 73% acceptance by delivering ready-to-merge artifacts behind assurance filters. For a reduction tool, the equivalent is a ready-to-apply patch: "delete these 14 tests," or "merge these 5 parametrized cases." Each should come with machine-checked guarantees:
  - same mutation kill set;
  - same line and branch coverage;
  - suite still passes.
- **Copy the assurance-filter pattern for deletions.** TestGen-LLM's pipeline (builds, passes N times, adds value) maps onto removal. A removal is "assured" only if the reduced suite:
  - passes repeatedly;
  - keeps every killed mutant killed;
  - keeps coverage;
  - is stable across seeds or orders, to avoid flaky-kill artifacts.
- **Handle equivalence before the user sees anything.** ACH's claim that the engineer "never sees an equivalent mutant" is the UX goal. For a gap-surfacing mode, run an equivalence or triviality filter (heuristic, plus an optional LLM judge) before reporting surviving mutants.
- **Concern-specific mutants raise perceived relevance.** Examples are ACH's privacy faults and Mutation Monkey's learned bug patterns. A Python tool could provide domain-focused operator packs (security, numeric boundaries, None-handling) rather than only generic AOR/ROR operators.
- **Use selection research for safety framing.** Meta and Google reduce test cost through selection rather than deletion. A deletion tool should offer a non-destructive "quarantine / skip-in-PR, run nightly" mode as a safer first step. This is an inference, not a documented Meta practice.

### Gaps
- I found no explicit Meta statement on deleting redundant or obsolete tests. Meta's public work emphasizes test generation and selection, not suite reduction.
- I could not verify engineer acceptance rates for TestGen-LLM directly from the paper.
- The Mutation Monkey paper's detailed reasons why developers declined to act were only available as a high-level summary.

## Other industry: Amazon, Microsoft, OSS companies, test-suite bloat and selection

### Takeaway
Beyond Google and Meta, public industrial evidence is thin. The published experience reports (fintech/PIT, a Mull nightly-build case study, interviews with open-source developers) consistently name speed and result usability as the main barriers. In OSS CI, the dominant pattern is incremental, PR-scoped mutation testing with a full baseline run on main or on a schedule. At Google, the evidence on suite bloat points to selection and re-run frequency rather than deletion.

### Cited Findings
- **Google TAP (Memon et al., "Taming Google-Scale Continuous Testing," ICSE-SEIP 2017).**
  - Of about 5.56 million test targets, about 5.08 million never failed. 91.3% passed at least once and never failed.
  - Tests that do fail tend to be "closer" to the code they test.
  - The authors suggest re-running rarely-failing tests less often, and stress eliminating or ignoring flaky tests.
  - Source: [Google PDF](https://research.google.com/pubs/archive/45861.pdf); [ACM DL](https://dl.acm.org/doi/10.1109/ICSE-SEIP.2017.16)
- **Fintech experience report (PIT).** Services with higher mutation scores were less error-prone, and PIT's compute and memory cost was minor. — [ACM DL 10.1145/3701625.3701629](https://dl.acm.org/doi/10.1145/3701625.3701629)
- **"Integrating Mutation Testing Into Developer Workflow: An Industrial Case Study" (ASE 2024, Mull, nightly builds).** Developers were mainly interested in the mutation score and mutant details. The authors recommend emphasizing those when presenting results. — [ACM DL](https://dl.acm.org/doi/pdf/10.1145/3691620.3695273)
- **"Mutation Testing in Practice: Insights from Open-Source Software Developers" (2024).** Popularity, usability and configurability drive adoption of mutation tools. Performance is "overwhelmingly" the main limitation. — [ResearchGate](https://www.researchgate.net/publication/379072181_Mutation_Testing_in_Practice_Insights_from_Open-Source_Software_Developers)
- **Extreme mutation testing (Descartes-style, pseudo-tested methods) in an industrial case study.** Developers saw it as supplemental to existing testing practice. — [arXiv 2103.08480](https://arxiv.org/html/2103.08480.pdf)
- **OSS CI pattern with Stryker.**
  - PRs run Stryker's `--incremental` mode on changed mutants only. Main runs the full set (`--incremental --force`) to rebuild the baseline and publish to the Stryker dashboard.
  - One project cut a roughly 17-minute job that had re-tested about 4,900 mutants on every PR.
  - Incremental mode can miss changes to untracked shared helpers. That project hashes those files to force re-runs.
  - Source: [brazilian-utils/javascript #613](https://github.com/brazilian-utils/javascript/pull/613)
  - Other repos post one upserted PR comment from a separate job without checkout, which keeps write tokens away from PR code. — [Ivy-Apps/nextjs-template #4](https://github.com/Ivy-Apps/nextjs-template/pull/4)
  - Others run full mutation only on a weekly non-gating schedule. — [deploy-kit #409](https://github.com/JorisJonkers-dev/deploy-kit/pull/409)
- **AI-agent-written code.** A 2026 practitioner article argues for mutation testing as the check on agent-written code and tests. — [awesome-testing.com, Aug 2026](https://www.awesome-testing.com/2026/08/mutation-testing-for-agent-written-code) (not read in full; title-level only)

### Inferences
- **Copy the incremental CI pattern.** The Stryker pattern (incremental on PR, full baseline on main, cache keyed on PR and SHA, one upserted PR comment) is a proven UX for a pytest tool. Include dependency hashing for conftest.py and fixtures, which is the Python analog of the "shared helpers" gap.
- **Two kinds of "dead weight."** The TAP finding that 91% of test targets never fail matches the user's premise that much of a suite is low-value. But "never fails" does not mean "redundant." Mutation kill-set subsumption is a more defensible deletion criterion than failure history. Failure history can be a secondary signal for prioritization only.
- **Speed is the most-cited adoption barrier.** The tool must:
  - map each test to the lines it covers (for example with coverage.py dynamic contexts) so only covering tests run per mutant;
  - support parallelism;
  - cache results across runs.

### Gaps
- I found no public Amazon, Microsoft, Zalando, Sentry, Uber or Spotify write-ups on mutation testing in CI or on deleting tests. Searches returned only Google/Meta and academic industrial case studies.
- I found no public industrial numbers on how often teams delete tests because of redundancy (as opposed to flakiness).

## Output formats and UX: what made results actionable, and what caused rejection

### Takeaway
Results got acted on when they were:
- shown inside the existing review workflow, next to the changed line;
- few in number and capped;
- rated with one click so the tool could learn;
- delivered as a concrete artifact (a test, a patch) that already passed automatic checks.

Rejection came from:
- unproductive or equivalent mutants (85% initially at Google);
- unfamiliarity with mutation testing (most Facebook developers);
- slowness (the main limitation for OSS developers);
- reasons outside the tool's control (about half of the Facebook developers declined to act).

### Cited Findings
- **Code-review surfacing.** Google surfaces mutants during code review and studied the effect on reviewer attention. Its system mainly targets changed, covered lines. — [Google PDF, SEIP 2018](https://research.google.com/pubs/archive/46584.pdf); [computer.org](https://www.computer.org/csdl/proceedings-article/icse-seip/2018/565901a163/1cJ0vFh1SDe)
- **Per-finding one-click feedback.** Each finding has a "Please fix" or "Not useful" button. Feedback-driven suppression raised the productive share from 80% to 89%. — [arXiv 2102.11378](https://arxiv.org/pdf/2102.11378) (via search extract)
- **Noise kills adoption.** The initial 85% unproductive rate was the central obstacle Google had to engineer away. — [arXiv 2102.11378](https://arxiv.org/abs/2102.11378v1)
- **Awareness gap and the acting gap.** Most Facebook developers did not know mutation testing. 24 of 26 agreed a mutant showed a testing gap, but only about half would act. — [arXiv 2010.13464](https://arxiv.org/abs/2010.13464)
- **Pre-verified artifacts lift acceptance.**
  - ACH tests came with a guarantee that they kill a mutant, and 73% were accepted. — [arXiv 2501.12862](https://arxiv.org/pdf/2501.12862)
  - JiTTests filters with an LLM-judge ensemble plus rules before escalating, and reports a 60% true-positive rate from engaged engineers. — [alphaxiv 2601.22832](https://www.alphaxiv.org/abs/2601.22832); [InfoQ](https://www.infoq.com/news/2026/04/meta-jit-testing-ai-detection/)
- **Score plus detail.** Developers in the Mull industrial case wanted both the mutation score and per-mutant details. — [ACM DL](https://dl.acm.org/doi/pdf/10.1145/3691620.3695273)
- **Performance is the main complaint** among OSS mutation-tool users. — [ResearchGate](https://www.researchgate.net/publication/379072181_Mutation_Testing_in_Practice_Insights_from_Open-Source_Software_Developers)

### Inferences (design lessons for the pytest reduction tool)
1. **Two outputs, two audiences.**
   - The PR/diff mode posts a single summary comment, plus line annotations (GitHub Checks / SARIF) only for the top-K surviving mutants on changed lines.
   - The audit mode writes a full HTML/JSON report and a proposed deletion patch.
2. **Every deletion suggestion should be "assured," in Meta style.** For each test proposed for removal, show:
   - the mutants it kills;
   - which other tests also kill each of them (the subsuming tests);
   - unique coverage lost (should be zero);
   - "verified: reduced suite passes x N runs."

   This turns "trust me" into evidence, the way TestGen-LLM and ACH did.
3. **Explain mutants in plain language.** Most developers do not know the concept (Facebook). Use a diff-style before/after snippet plus "no test failed when `>` was changed to `>=` on line 42."
4. **Make suppression easy and learnable.** Provide inline pragmas and a config-level arid-pattern list. Optionally record "not useful" dismissals to a file that future runs honor. This mirrors Google's feedback-driven arid-node rules.
5. **Cap and rank.** Use one mutant per line and at most about 7 findings per file in PR mode (Google). Rank deletion candidates by confidence (strict subsumption vs. near-duplicate) and by runtime saved.
6. **Be fast or be ignored.** Measure per-test coverage once, run only covering tests per mutant, use incremental caches keyed on source, test and conftest hashes, and use pytest-xdist parallelism.
7. **Treat flaky tests separately.** Google and Meta both flag flakiness as a confound. A mutant "killed" only by a flaky test is not a real kill, and a flaky test must not anchor a subsumption decision. Re-run kills to confirm them.
8. **Measure the tool by acceptance rate.** Track the share of suggestions accepted vs. dismissed, as Google's 82%/89% and Meta's 73% figures did. This lets the project report its own precision.

### Gaps
- I found no published A/B comparison of UX formats for mutation results (PR comment vs. dashboard vs. IDE).
- I found no data on developer acceptance of automated test deletion suggestions specifically (as opposed to test additions). This appears to be an open area. The tool would be breaking new ground, so it should be conservative: dry-run by default, with explicit evidence attached to every suggestion.
