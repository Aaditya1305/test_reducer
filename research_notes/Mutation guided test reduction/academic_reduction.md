# Academic literature on test-suite reduction (TSR), especially mutation-based reduction, for a Python/pytest mutation-guided reducer

Method note: Full-text fetches were blocked in this session (hosts mir.cs.illinois.edu, www.ideals.illinois.edu and personal.utdallas.edu did not resolve). Findings come from web-search abstracts, snippets and secondary citations. Numbers marked "secondary" are reported by citing papers or search summaries and were not checked against the original PDF. Open-access PDFs worth reading in full are listed in the Gaps sections.

## Q1. Coverage-based vs mutation-based reduction: fault-detection loss and typical reduction ratios

### Takeaway
Results conflict. With coverage held constant, Wong et al. found little or no loss. Rothermel et al. found that loss can be severe (secondary figure: about 80% size reduction with about 48% fault-detection loss on Siemens-style C programs). On modern Java open-source projects, requirement-adequate reduction usually removes about 50-70% or more of tests. Coverage-based reduction then loses a noticeable share of mutant and fault detection. Reduction that keeps killed mutants loses less, and its results are more stable across versions. On real CI failures, reduced suites can still miss up to 52.2% of failed builds. A tool should therefore preserve the killed-mutant set, not only coverage, and should still warn that no reduction is risk-free.

### Cited Findings
- **Wong, Horgan, London, Mathur**, "Effect of Test Set Minimization on Fault Detection Effectiveness", ICSE 1995, extended in *Software: Practice and Experience* 28(4):347-369, 1998. With code coverage held constant while the test set shrinks, there was "little or no reduction in the fault detection effectiveness." Coverage mattered more than size. — [Wiley SPE 1998](https://onlinelibrary.wiley.com/doi/abs/10.1002/(SICI)1097-024X(19980410)28:4%3C347::AID-SPE145%3E3.0.CO;2-L); [Semantic Scholar](https://www.semanticscholar.org/paper/Effect-of-Test-Set-Minimization-on-Fault-Detection-Wong-Horgan/091ba564d53e2bc7f2228af57f43f625a9019db8)
- Wong et al. followed this with a block-coverage case study on a space application: *Journal of Systems and Software* 48(2):79-89, 1999. — [ResearchGate](https://www.researchgate.net/publication/3713534_Test_set_size_minimization_and_fault_detection_effectiveness_A_case_study_in_a_space_application)
- **Rothermel, Harrold, Ostrin, Hong**, ICSM 1998, extended as **Rothermel, Harrold, von Ronne, Hong**, "Empirical studies of test-suite reduction", *STVR* 2002. The fault-detection capability of reduced suites "can be severely compromised." This directly contradicts Wong et al. — [STVR 2002 (zendy)](https://zendy.io/title/10.1002/stvr.256)
- Secondary: a citing paper says Rothermel et al.'s minimized suites averaged about 80% size reduction while losing about 48% of fault-detection effectiveness. This figure was not checked against the original. — summary of search results citing [STVR 2002](https://zendy.io/title/10.1002/stvr.256)
- Later work treats the Wong vs Rothermel disagreement as unresolved. It notes that Rothermel et al. and Jones & Harrold found reduced suites "can be dramatically worse" at fault finding. — [Zhang et al. ISSRE 2011](https://mir.cs.illinois.edu/marinov/publications/ZhangETAL11JUnitReduction.pdf); [Heimdahl & George, model-based tests](https://conservancy.umn.edu/bitstream/handle/11299/217327/131_heimdahl_m.pdf?sequence=1)
- **Zhang, Marinov, Zhang, Khurshid**, "An Empirical Study of JUnit Test-Suite Reduction", ISSRE 2011, pp. 170-179. The study compared Greedy, HGS, GRE and ILP on 19 versions of 4 Java programs (1.9-80 KLoC). The traditional techniques shrank JUnit suites "while keeping most of their fault-detection capability." Per-technique numbers were not retrieved. — [ACM DL](https://dl.acm.org/doi/10.1109/ISSRE.2011.26); [PDF](https://mir.cs.illinois.edu/marinov/publications/ZhangETAL11JUnitReduction.pdf)
- **Shi, Gyori, Gligoric, Zaytsev, Marinov**, "Balancing Trade-offs in Test-Suite Reduction", FSE 2014, pp. 246-256:
  - Subjects: 18 Java projects, 261,235 tests, 3,590 commits.
  - Uses killed mutants as reduction requirements, evaluates "inadequate" reduction (which does not satisfy every requirement), and proposes evolution-aware metrics.
  - Result: reduction "does not significantly impact killed mutants" (only a slight increase in loss of killed mutants, whatever requirement was used). Statement-coverage-based reduction was less stable across versions than killed-mutant-based reduction, for all three sizes considered.
  - Sources: [ACM DL](https://dl.acm.org/doi/10.1145/2635868.2635921); [PDF (Gligoric)](https://users.ece.utexas.edu/~gligoric/papers/ShiETAL14EvolRed.pdf); [PDF (Shi)](https://mir.cs.illinois.edu/awshi2/publications/FSE2014.pdf); [project page](https://mir.cs.illinois.edu/evolred/)
- **Shi, Gyori, Mahmood, Zhao, Marinov**, "Evaluating Test-Suite Reduction in Real Software Evolution", ISSTA 2018, pp. 84-94:
  - Uses real CI failed builds instead of seeded faults.
  - Defines Failed-Build Detection Loss (FBDL): the percentage of failed builds in which the reduced suite misses some fault that the original suite detects.
  - Result: FBDL is up to **52.2%**, which is higher than traditional TSR metrics (coverage or mutant loss) suggest.
  - Search snippets report average size reductions of **51.9%** and **61.1%** ("Red.Size %") for its configurations (secondary).
  - Sources: [ACM DL](https://dl.acm.org/doi/10.1145/3213846.3213875); [PDF](https://mir.cs.illinois.edu/marinov/publications/ShiETAL18TSRinReal.pdf); [ISSTA PDF](https://mir.cs.illinois.edu/gyori/pubs/issta18.pdf)
- **Noemmer & Haas**, "An Evaluation of Test Suite Minimization Techniques", SWQD 2020 (Teamscale/CQSE). On open-source projects, the size and execution time of all suites "can be reduced by over 70% on average," but fault-detection capability drops by "around 12.5%" on average. — [Springer](https://link.springer.com/chapter/10.1007/978-3-030-35510-4_4); [PDF](https://teamscale.com/hubfs/26978363/Publications/2020-test-suite-minimization-swqd.pdf)
- **Heimdahl & George**, "Test-Suite Reduction for Model Based Tests: Effects on Test Quality and Implications for Testing" (ASE 2004). Reduction while preserving coverage of model-based tests lowered fault finding. — [PDF](https://ase-conferences.org/olbib/131.pdf)
- **Hao, Zhang, Wu, Mei, Rothermel**, "On-Demand Test Suite Reduction", ICSE 2012, pp. 738-748:
  - Keeps the original requirements covered but bounds fault-detection loss: at most a user-given percentage of loss, for at least a given percentage of instances.
  - Gathers per-statement fault-detection-loss statistics, then solves an integer linear program (ILP).
  - The 2012 result numbers were not retrieved.
  - Source: [DOI](https://doi.org/10.1109/ICSE.2012.6227144)
- An ESEM 2018 study, "An empirical study of inadequate and adequate test suite reduction approaches", compares requirement-adequate reduction with reduction that deliberately does not keep every requirement. — [ACM DL](https://dl.acm.org/doi/10.1145/3239235.3240497)

### Inferences
- Typical size reduction for adequacy-preserving reduction on real Java suites is about **50-70% or more** (51.9-61.1% in ISSTA'18, over 70% in SWQD'20). A Python tool will probably see similar or larger reductions on bloated suites. LLM-generated suites are an especially likely case.
- Loss depends on the criterion. Coverage-only reduction is the weakest guarantee. Killed-mutant reduction keeps more fault detection and is more stable across versions (FSE'14). Even so, real-fault loss (FBDL up to 52.2%) is much larger than mutant-based metrics show. Users should be told that "same mutation score" does not mean "same bug-finding ability."
- Arguments FOR keeping the killed-mutant set AND line coverage: Wong (coverage preserves most fault detection) and FSE'14 (mutants beat statement coverage) are complementary. Taking the union of requirements costs some reduction but protects against both mutant-generation blind spots and uncovered code. No paper found argues against the union. The literature only notes that adding requirements reduces the size reduction.

### Gaps
- Exact FSE 2014 numbers (percentage size reduction and percentage mutant loss per criterion) were not retrieved, because full text could not be fetched. The PDF at https://users.ece.utexas.edu/~gligoric/papers/ShiETAL14EvolRed.pdf has the tables.
- Exact Wong 1995/1998 percentages and Rothermel 2002 per-program numbers were not verified.
- No peer-reviewed study was found that does mutation-based reduction specifically on Python/pytest projects.

## Q2. Do reduced suites lose fault detection on future versions?

### Takeaway
Yes, though by mutant metrics the loss is modest. Measured on real CI failures it is large. FSE 2014 found coverage loss over later versions to be fairly stable (median drop of at most 0.77 percentage points) and killed-mutant-based reduction to be more stable than statement-based reduction. FSE 2015 found TSR can lose up to 5.93% of change-related killed mutants, where safe regression test selection (RTS) loses none. ISSTA 2018 found up to 52.2% of real failed builds missed.

### Cited Findings
- FSE 2014 defines "statement coverage loss between two project versions" to measure how evolution affects a reduced suite. The loss numbers "stay fairly stable, dropping on median by at most 0.77 percentage points even after many software evolutions." Statement-coverage-based reduction was less stable across versions than killed-mutant-based reduction. — [FSE'14 PDF](https://users.ece.utexas.edu/~gligoric/papers/ShiETAL14EvolRed.pdf); [ACM DL](https://dl.acm.org/doi/10.1145/2635868.2635921)
- **Shi, Yung, Gyori, Marinov**, "Comparing and Combining Test-Suite Reduction and Regression Test Selection", ESEC/FSE 2015, pp. 237-247:
  - Subjects: 4,793 commits from 17 open-source projects.
  - RTS ran on average about 40.15 percentage points fewer tests than TSR.
  - TSR "could lose substantial fault-detection capability for the changes," while safe RTS lost none.
  - Secondary: TSR loses up to **5.93%** of change-related killed mutants.
  - Sources: [ResearchGate](https://www.researchgate.net/publication/299909646_Comparing_and_combining_test-suite_reduction_and_regression_test_selection); [PDF](https://mir.cs.illinois.edu/marinov/publications/ShiETAL15ReductionSelection.pdf)
- ISSTA 2018 accounts for new tests added during evolution and maps failures to faults. FBDL is up to 52.2%, which is higher than traditional TSR metrics suggest. — [ACM DL](https://dl.acm.org/doi/10.1145/3213846.3213875)
- A follow-up study (arXiv 2207.12733) examines how TSR and RTS strategies interact. — [arXiv](https://arxiv.org/html/2207.12733v1)

### Inferences
- A reduced suite computed on commit N is a snapshot. Tests that were redundant at N can become uniquely fault-revealing at N+k as code changes. Design implications:
  - Recommend periodic re-reduction, or present results as "candidates to delete or quarantine" rather than as safe deletions.
  - Prefer "deselect in fast CI, keep in nightly or full runs" over deleting files.
  - Combining with RTS (FSE'15) is better than deleting tests permanently.

### Gaps
- The exact numbers for killed-mutant loss on future versions in FSE 2014 were not retrieved.

## Q3. Algorithms: Greedy, GE, GRE, HGS, ILP / exact, multi-objective, FAST; how close greedy is to optimal

### Takeaway
Minimization is a set-cover problem, which is NP-complete. In practice, heuristics that handle essential tests first (GE, GRE) give suites the same size as or smaller than plain greedy. Exact methods (ILP, max-flow) beat greedy by about 5-15% in suite size, at a higher compute cost. At pytest scale (thousands of tests by thousands of mutants), ILP with a modern solver is usually feasible and gives a provably minimal result. A sound design is "essential tests first, then greedy, then optional ILP for exact minimality." Multi-objective and black-box similarity methods (FAST-R, ATM, LTM) trade guarantees for speed.

### Cited Findings
- **Yoo & Harman**, "Regression testing minimization, selection and prioritization: a survey", *STVR* 22(2), 2012. This is the standard survey. It covers minimization as a set-cover problem and lists greedy, HGS, GRE, ILP and multi-objective approaches. — [PDF](https://www.cse.chalmers.se/~feldt/advice/yoo_2010_regression_testing_survey.pdf); [ResearchGate](https://www.researchgate.net/publication/227567687_Regression_testing_minimization_selection_and_prioritization_A_survey)
- A study cited in that literature found suites minimized with "delayed greedy" to be the same size or smaller than those from classical greedy or HGS. — [Yoo & Harman survey](https://www.cse.chalmers.se/~feldt/advice/yoo_2010_regression_testing_survey.pdf)
- Empirical analysis of the Greedy, GE (Greedy Essential) and GRE (Greedy Redundant Essential) heuristics:
  - GE and GRE give similar-sized minimized suites. Plain Greedy gives equal or larger suites.
  - GRE gives the smallest suite when the overlap ratio is between 2 and 15.
  - Source: [ACM (ISEC 2021)](https://dl.acm.org/doi/fullHtml/10.1145/3452383.3452389)
- **Gotlieb & Marijan**, "FLOWER: Optimal Test Suite Reduction as a Network Maximum Flow", ISSTA 2014. FLOWER beats a non-optimized ILP approach by 15-3000x in time to an optimal solution, and beats simple greedy by **5-15% in reduced-suite size**. — [ResearchGate](https://www.researchgate.net/publication/266659283_FLOWER_optimal_test_suite_reduction_as_a_network_maximum_flow)
- Zhang et al. (ISSRE 2011) included ILP alongside Greedy, HGS and GRE. When greedy is never used during GRE-style reduction, the result is exactly the minimal representative set. — [PDF](https://mir.cs.illinois.edu/marinov/publications/ZhangETAL11JUnitReduction.pdf)
- "An Empirical Study of Greedy Test Suite Minimization Techniques Using Mutation Coverage" (TU Graz, IEEE, 2023) evaluates greedy-family minimization with mutation coverage as the requirement. — [IEEE](https://ieeexplore.ieee.org/abstract/document/10160008); [PDF](https://tugraz.elsevierpure.com/ws/portalfiles/portal/70135366/An_Empirical_Study_of_Greedy_Test_Suite_Minimization_Techniques_Using_Mutation_Coverage.pdf)
- Multi-criteria and exact formulations:
  - Lin et al., "Nemo: Multi-Criteria Test-Suite Minimization with Integer Nonlinear Programming", ICSE 2018. — [PDF](https://ics.uci.edu/~seal/publications/2018_ICSE_Nemo.pdf)
  - Multi-objective ILP for multi-criteria minimization, "towards sound and complete solutions" (TOSEM 29(3), 2020). — [ACM](https://doi.org/10.1145/3392031)
  - JSS 2020, an effective formulation of the multi-criteria problem. — [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0164121220301059)
  - "Fine-grained test minimization", ICSE 2018 (reduces statements inside tests). — [ACM](https://dl.acm.org/doi/10.1145/3180155.3180203)
- Black-box, similarity-based reduction (no coverage or mutants needed):
  - FAST-R (Cruciani, Miranda, Verdecchia, Bertolino, ICSE 2019) is much faster than white-box techniques.
  - ATM (Pan, Ghaleb, Briand, 2023): when running only 50% of tests, the average fault detection rate (FDR) was 0.82, compared with 0.61 for FAST-R and 0.52 for random.
  - LTM (Pan et al., IEEE TSE 2024) uses language-model embeddings and reaches an average FDR of 0.83 (UniXcoder/Cosine), compared with 0.81 for ATM. LTM is more scalable but needs a GPU to run efficiently.
  - Sources: [ATM arXiv](https://arxiv.org/pdf/2210.16269); [LTM arXiv](https://arxiv.org/html/2304.01397v4); [LTM TSE](https://www.computer.org/csdl/journal/ts/2024/11/10697930/20Fh2I50UKI)
- "Scalable Similarity-Aware Test Suite Minimization with Reinforcement Learning" (2024). — [arXiv](https://arxiv.org/pdf/2408.13517)

### Inferences
- Recommended algorithm:
  1. Remove tests whose requirement vectors are identical (exact duplicates).
  2. Take the essential tests, i.e. tests that are the sole killer of some mutant or the sole coverer of some line. These are mandatory in every adequate subset.
  3. Remove tests whose requirement sets are dominated by another test (GRE-style).
  4. Run greedy on what remains.
  5. Optionally, run an ILP pass (e.g. OR-Tools, PuLP or HiGHS) with a time limit to prove minimality or improve on greedy by the roughly 5-15% FLOWER reported.
  This "essential-first plus greedy" order matches what the GE/GRE results support.
- Tie-breaking matters to users. When several tests cover the same requirements, prefer the faster, assertion-rich, non-flaky test. Multi-objective work (Nemo, MO-ILP) supports using runtime as a secondary objective.
- Minimal suites are not unique. There can be many optimal subsets, so the tool should not claim that a specific test is "the" essential one unless it is truly essential (sole killer).

### Gaps
- No direct primary numbers were retrieved for the greedy vs ILP size gap on mutation requirements in Python. The FLOWER figure of 5-15% is for coverage requirements.
- Lin/Tang's "irreplaceable tests" papers were not retrieved.

## Q4. Test-suite reduction that preserves fault localization

### Takeaway
Classic adequacy-preserving reduction hurts spectrum-based fault localization (Yu, Jones, Harrold, ICSE 2008). Tests that look redundant for detection can still be valuable for diagnosis. Combined criteria exist (Vidács et al., 2014).

### Cited Findings
- **Yu, Jones, Harrold**, "An empirical study of the effects of test-suite reduction on fault localization", ICSE 2008, pp. 201-210. The study applied 10 reduction strategies to 8 programs and measured 4 fault-localization techniques. Effectiveness varies with the strategy, and there is a clear trade-off between reduction and fault localization. — [ACM DL](https://dl.acm.org/doi/10.1145/1368088.1368116); [ResearchGate](https://www.researchgate.net/publication/221555194_An_empirical_study_of_the_effects_of_test-suite_reduction_on_fault_localization)
- **Vidács, Beszédes, Tengeri et al.**, "Test suite reduction for fault detection and localization: a combined approach", CSMR-WCRE 2014 (Antwerp). Results were not retrieved. — cited in [Cost-effective testing based fault localization with distance based test-suite reduction](https://link.springer.com/article/10.1007/s11432-016-9057-8)
- Distance-based TSR (DTSR) reduces suite size and fault-localization time while keeping localization effectiveness "close to" that of the full suite. — [Springer, Sci China](https://link.springer.com/article/10.1007/s11432-016-9057-8)

### Inferences
- A "duplicate" test (identical kill set) still adds diagnostic signal if it has different assertions or names a different scenario. The tool should warn that removing tests can weaken failure triage.

### Gaps
- Quantitative fault-localization loss numbers were not retrieved.

## Q5. Mutant subsumption, redundant and minimal mutants, distinguishing adequacy: implications for using mutants as reduction requirements

### Takeaway
Raw mutant sets contain many subsumed (redundant) mutants. They inflate mutation scores and bias experiments: 62% Type I errors in uncontrolled studies, and about 68% of surveyed papers were potentially vulnerable. For reduction, redundant mutants mostly cancel out: a test set that kills all subsuming (dominator) mutants kills all mutants. Collapsing mutants with identical kill vectors therefore gives the same reduced suite with a much smaller set-cover instance. Reported scores should be computed over subsuming mutants (or noted as possibly inflated). The distinguishing (diversity-aware) criterion of Shin, Yoo and Bae keeps more tests than the kill-only criterion and gives higher fault detection even after controlling for size.

### Cited Findings
- **Ammann, Delamaro, Offutt**, "Establishing Theoretical Minimal Sets of Mutants", ICST 2014, pp. 21-30. Uses dynamic subsumption with respect to a test set. Shows how to minimize a mutant set efficiently with respect to a set of tests. — [ACM proceedings](https://dl.acm.org/doi/proceedings/10.5555/2624302); described in [Theoretical Framework for Mutation-Based Testing (arXiv 1601.06466)](https://arxiv.org/html/1601.06466v1)
- **Kurtz, Ammann, Delamaro, Offutt, Deng**, "Mutant Subsumption Graphs", Mutation workshop / ICSTW 2014, pp. 176-185. A graph model of redundancy among mutants. Later work by Kurtz et al. covers static analysis of subsumption and the utility of dominator mutants. — [arXiv 1601.06466](https://arxiv.org/pdf/1601.06466); [Static analysis of mutant subsumption](https://www.semanticscholar.org/paper/Static-analysis-of-mutant-subsumption-Kurtz-Ammann/a74816b6890f80ed566ec89bf054cd8c5c9a5a68)
- **Papadakis, Henard, Harman, Jia, Le Traon**, "Threats to the Validity of Mutation-Based Test Assessment", ISSTA 2016, pp. 354-365:
  - Mixing subsumed and subsuming mutants causes Type I errors in about **62%** of arbitrary experiments without countermeasures.
  - About **68%** of recent mutation-based papers surveyed were potentially vulnerable.
  - The authors recommend metrics that count only subsuming mutants.
  - Sources: [UCL PDF](https://discovery.ucl.ac.uk/id/eprint/1508136/1/ISSTA16.pdf); [ACM](https://dl.acm.org/doi/pdf/10.1145/2931037.2931040)
- "Measuring Effectiveness of Mutant Sets" (UCI, 2016) and "Do Mutation Reduction Strategies Matter?" (Gopinath et al.) discuss how mutant-set selection affects measured adequacy. — [UCI PDF](https://stairs.ics.uci.edu/papers/2016/Measuring_Effectiveness_of_Mutant_Sets.pdf); [ResearchGate](https://www.researchgate.net/publication/290995969_Do_Mutation_Reduction_Strategies_Matter)
- **Shin, Yoo, Bae**, "A Theoretical and Empirical Study of Diversity-Aware Mutation Adequacy Criterion", IEEE TSE 44(10):914-931, 2018 (precursor at ICSTW 2016):
  - Defines the distinguishing mutation adequacy (d-criterion). A test set must not only kill mutants but also *distinguish* every pair of mutants (and the original) by their test-outcome vectors. The traditional kill-only criterion is the k-criterion.
  - Result: the d-criterion gives higher fault-detection effectiveness than the k-criterion even after accounting for test-suite size.
  - Sources: [ACM/IEEE](https://dl.acm.org/doi/10.1109/TSE.2017.2732347); [preprint PDF](https://coinse.github.io/publications/pdfs/Shin2017rw.pdf); [KAIST](https://pure.kaist.ac.kr/en/publications/a-theoretical-and-empirical-study-of-diversity-aware-mutation-ade/)
- Follow-up: the same group's mutation-based test prioritization study (STVR 2019) found no single best technique across kill-only and diversity-aware criteria. — [arXiv 1709.04631](https://arxiv.org/pdf/1709.04631)
- **Papadakis, Kintis, Zhang, Jia, Le Traon, Harman**, "Mutation Testing Advances: An Analysis and Survey", *Advances in Computers* 2019:
  - Treats redundant (subsumed) and equivalent mutants as main sources of bias in mutation scores.
  - Recommends subsuming-mutant-based measurement and TCE-style filtering.
  - Source: [survey PDF](https://mutationtesting.uni.lu/survey.pdf)

### Inferences
- **For reduction requirements:**
  - Group mutants by identical kill vectors over the current suite, then keep one representative per class. This is safe, because the set-cover solution is unchanged, and it is fast.
  - Further pruning to dominator mutants (those not subsumed by any other, computed dynamically over the current suite) is also safe for the purpose of preserving the killed-mutant set. Keeping the dominator set killed implies all subsumed mutants are killed, *with respect to the current test pool*.
- **For reporting:** say "mutation score preserved" over the killed set. Optionally also report a subsuming-mutant score, so users are not misled by inflated raw scores (ISSTA'16).
- **Distinguishing criterion:** an optional "strict" mode could require keeping the mutant-distinguishing partition, not only the killed set. Shin et al. show this keeps more fault detection, at the cost of less reduction. This is the most principled academic basis for a "conservative" setting.
- **Labelling tests:**
  - "Duplicate" means an identical kill vector (and coverage) to another test.
  - "Subsumed" means the test's kill set is a strict subset of another single test's kill set.
  - Both labels are well-defined relative to the mutant set used. They are *not* absolute properties, because a different or larger mutant set (or a future version) can separate the tests. The tool should state this caveat.

### Gaps
- Percentages of redundant or subsumed mutants in typical mutant sets were not retrieved. Ammann et al. and Kurtz et al. report that minimal sets are much smaller than full sets, but exact figures were not verified here.

## Q6. Equivalent mutants (TCE) and their effect

### Takeaway
About 5-7% of all generated mutants can be cheaply proven equivalent by Trivial Compiler Equivalence (TCE), and a similar share are duplicates of other mutants. Equivalent mutants cannot be killed. In reduction they are harmless, since they never enter the killed set, but they deflate scores. Duplicate mutants are handled automatically by kill-vector grouping.

### Cited Findings
- **Papadakis, Jia, Harman, Le Traon**, "Trivial Compiler Equivalence: A Large Scale Empirical Study of a Simple, Fast and Effective Equivalent Mutant Detection Technique", ICSE 2015 (C programs):
  - Subjects: 6 large open-source programs plus 18 benchmark programs with hand-analysed equivalent mutants.
  - TCE detects about **30%** of all equivalent mutants. That amounts to 9,551 mutants, or **7.4% of all mutants**.
  - TCE also detects duplicated mutants.
  - Sources: [UCL PDF](https://discovery.ucl.ac.uk/1499169/1/Jia_Trivial_Compiler_mutation-testing-papadakis-icse15.pdf); [Semantic Scholar](https://www.semanticscholar.org/paper/Trivial-Compiler-Equivalence:-A-Large-Scale-Study-a-Papadakis-Jia/e353fbf21e5a5dfb52a74a43a6e805230dbae004)
- **Kintis, Papadakis, Jia, Malevris, Le Traon, Harman**, "Detecting Trivial Mutant Equivalences via Compiler Optimisations", IEEE TSE 2018 (adds Java):
  - Using Soot, about **5.7%** of Java mutants are equivalent on average (range 1-18%). Another copy reports 6% equivalent and 5% duplicated. Duplicates range from 2% to 17%.
  - TCE finds about half of equivalent mutants in Java, compared with one third in C.
  - Sources: [UCL PDF](https://discovery.ucl.ac.uk/id/eprint/1573723/7/Jia_07882714.pdf); [ResearchGate](https://www.researchgate.net/publication/315466480_Detecting_Trivial_Mutant_Equivalences_via_Compiler_Optimisations)
- "Equivalent Mutants in the Wild: Identifying and Efficiently Suppressing Equivalent Mutants for Java Programs", ISSTA 2024. — [ACM](https://dl.acm.org/doi/10.1145/3650212.3680310)

### Inferences
- A Python analogue of TCE would compare the normalized AST (`ast.dump`) or CPython bytecode (`compile()` then `dis` or `co_code`) of each mutant with the original and with other mutants. This is cheap and removes some equivalent and duplicate mutants before running them, saving mutation-run time.
- For reduction correctness, equivalent mutants do not matter: they are never killed, so they never become requirements. They matter only for the reported score and for wasted time. The tool should report "surviving mutants (may include equivalents)" and not imply that tests are inadequate.

### Gaps
- No peer-reviewed TCE study for Python was found.

## Q7. Test redundancy definitions: identical kill sets, subsumed tests, pseudo-tested methods, assertion-free tests

### Takeaway
"Kills 0 mutants" is a strong but not conclusive redundancy signal. Pseudo-tested methods (code that is covered but whose body can be removed without any test failing) are common, in every project studied. They show that coverage-based "necessity" overstates test value. Mutation-based necessity is the more defensible criterion. Tests that kill nothing may still be legitimate: smoke or crash tests, tests of code the mutator does not mutate, or tests whose value lies in side-effect or performance checks.

### Cited Findings
- **Niedermayr, Juergens, Wagner**, "Will My Tests Tell Me If I Break This Code?", CSD@ICSE 2016. Uses "extreme mutation", i.e. removing whole method bodies. Across 14 open-source projects, pseudo-tested methods ranged from about 6% to 53%. One version reports about 9-19% of test-executed methods pseudo-tested in projects with unit tests. — [arXiv 1611.07163](https://arxiv.org/pdf/1611.07163)
- **Vera-Pérez, Danglot, Monperrus, Baudry**, "A Comprehensive Study of Pseudo-tested Methods", *Empirical Software Engineering* 2019:
  - Pseudo-tested methods appeared in all 21 Java projects studied, ranging from 2 (commons-cli) to 473 (jfreechart).
  - Among non-void, non-boolean methods, 916 pseudo-tested methods made up 36% of the total.
  - In a manual review with developers, fewer than 30% of 101 pseudo-tested methods were "clearly worth additional testing" (23% for sat4j-core and spoon).
  - Sources: [arXiv](https://arxiv.org/pdf/1807.05030); [HAL](https://inria.hal.science/hal-01867423/document)
- Descartes, a PIT engine for detecting pseudo-tested methods via extreme mutation (tool demo, 2018). — [arXiv 1811.03045](https://arxiv.org/pdf/1811.03045)
- Shin, Yoo and Bae's distinguishing criterion (Q5) shows that two tests killing the *same set* of mutants can still be told apart by *which* mutants each fails on. A test is needed under the d-criterion if dropping it merges two mutant equivalence classes. — [TSE 2018 preprint](https://coinse.github.io/publications/pdfs/Shin2017rw.pdf)

### Inferences
- The proposed labels map onto the literature as follows:
  - **"duplicate"** means an identical kill vector. It is safe to drop all but one under the k-criterion. It may be needed under the d-criterion, or for fault localization (Yu et al. 2008).
  - **"subsumed"** means the kill set is a strict subset of one other test's kill set. This is the classic GRE "redundant" test.
  - **"kills 0 mutants"** is the strongest signal. It suggests an assertion-free or pseudo-test, *or* code outside the mutated scope.
- All labels should be qualified: "relative to N mutants generated by operators X on files Y at commit Z." Also cross-check with line coverage. A test that kills 0 mutants but uniquely covers lines points to a gap in the mutant set (operators not applied, or survivors) and not necessarily to a useless test. This is a concrete argument for preserving coverage AND killed mutants.
- Extreme mutation (replacing a function body with `return None` or a default) is a cheap first pass for Python. It finds pseudo-tested functions quickly and with far fewer mutants. This follows Niedermayr 2016 and Descartes.

### Gaps
- No peer-reviewed quantification of assertion-free tests or test smells as predictors of zero-kill tests was found in this pass.

## Q8. Recent work (2020-2026) on reduction for very large or LLM-generated suites

### Takeaway
The recent reduction literature has moved toward scalable black-box, similarity-based minimization (FAST-R 2019, ATM 2023, LTM 2024, RL-based 2024, change-proneness 2026). These methods trade adequacy guarantees for speed. No peer-reviewed study was found that specifically measures redundancy in LLM-generated suites and reduces it with mutation analysis. This looks like an open niche.

### Cited Findings
- Cruciani, Miranda, Verdecchia, Bertolino, "Scalable Approaches for Test Suite Reduction" (FAST-R), ICSE 2019. Uses only test code and is much more efficient than white-box techniques. — summarized in [ATM arXiv](https://arxiv.org/pdf/2210.16269)
- **Pan, Ghaleb, Briand**, ATM (AST-based test minimizer, ICSE 2023 / arXiv 2210.16269). Average FDR of 0.82 at a 50% budget, compared with 0.61 for FAST-R and 0.52 for random. Minimization time grows rapidly with suite size. — [arXiv](https://arxiv.org/pdf/2210.16269)
- **Pan, Ghaleb, Briand**, LTM, IEEE TSE 2024. Uses language-model embeddings (best: UniXcoder with cosine similarity). Average FDR 0.83, compared with 0.81 for ATM. — [TSE](https://www.computer.org/csdl/journal/ts/2024/11/10697930/20Fh2I50UKI); [arXiv](https://arxiv.org/html/2304.01397v4)
- "Method-level Change-proneness: A Better Metric for Black-box Test Suite Minimization" (arXiv 2605.15232, 2026). Reports accuracy/FDR of 0.67/0.81 for ATM and 0.71/0.84 for LTM in its comparison, and notes LTM needs a GPU. — [arXiv](https://arxiv.org/html/2605.15232)
- "Scalable Similarity-Aware Test Suite Minimization with Reinforcement Learning" (arXiv 2408.13517, 2024). — [arXiv](https://arxiv.org/pdf/2408.13517)
- "Requirements Coverage-Guided Minimization for Natural Language Test Cases" (arXiv 2505.20004, 2025). — [arXiv](https://arxiv.org/html/2505.20004)
- PRIMG (2025): mutation-guided LLM test generation for Solidity. Reports smaller suites with mutation coverage maintained, and frames redundancy via "minimal mutation". — [ACM](https://dl.acm.org/doi/10.1145/3756681.3756991)
- Related preprints whose content was not verified: "On the Risks of using LLM-Generated Tests for Regression Testing" (arXiv 2610.11835) and "Beyond Coverage and Mutation: A Blind-Spot Analysis of LLM-Generated Unit Tests" (arXiv 2610.32548). — [arXiv 2610.11835](https://arxiv.org/pdf/2610.11835); [arXiv 2610.32548](https://arxiv.org/pdf/2610.32548)

### Inferences
- A mutation-guided reducer for pytest has a clear position. It gives a *white-box adequacy guarantee* ("every mutant killed before is still killed, every line covered before is still covered"), which black-box similarity methods (ATM, LTM, FAST-R) cannot give. The cost is running mutation analysis.
- Similarity methods could serve as a cheap pre-filter or as a tie-breaker.
- LLM-generated suites are likely heavy in near-duplicates. This suggests a large reduction potential, but the claim is not quantified in the peer-reviewed literature found here.

### Gaps
- No peer-reviewed numbers were found on reduction ratios for LLM-generated Python/pytest suites.
- The arXiv 2026 preprints above were seen only as titles or reference lists. Their claims are unverified.
- Prior art noted but not evaluated: a GitHub project "mutrim" (illumination-k/mutrim) has an issue proposing inadequate reduction to a target fraction of requirements (`-retain`), citing the FSE'14 idea that keeping about 95% of killed mutants removes many more tests. This is a secondary, non-peer-reviewed claim. — [GitHub issue](https://github.com/illumination-k/mutrim/issues/38)
