# Adoption Drivers for Open-Source Developer Tools (launch planning for "test-reducer")

> Research environment note (important for the report writer): this session's network blocked direct access to hn.algolia.com, api.github.com (gh), arxiv.org and *.github.io. All findings below come from web-search result summaries, with the original URLs cited. Exact HN point counts for specific historical posts (ruff, uv, rich, mutmut, cargo-mutants, Aider, repomix, llm) and live star counts could NOT be retrieved, so they are listed as gaps rather than guessed. Numbers quoted from search summaries should be spot-checked against the primary source before publication.

## 1. What do empirical studies say drives GitHub stars?

### Takeaway
Peer-reviewed work (Borges & Valente, JSS 2018; Borges, Hora & Valente, ICSME 2016) finds that stars come in bursts right after public release and after promotion on social/news sites, especially Hacker News. Most repos grow slowly, and only a small minority go viral. Recent 2025-2026 work puts numbers on the Hacker News bump: on average about +121 stars at 24h, +189 at 48h and +289 at 7 days for AI tools. Upvotes predict stars only weakly, and comments barely predict them at all. Fake-star campaigns are now common enough that star counts get extra scrutiny.

### Cited Findings
- **Borges & Valente, "What's in a GitHub Star?" (JSS vol. 146, pp. 112-129, 2018; arXiv 1811.07643):**
  - Organization-owned repos have more stars than individually owned ones.
  - Star counts do not track repo age, but they do correlate with forks.
  - Active promotion, especially on social media, matters a lot for star counts. A highlight says fast star growth is often the result of promotion on social sites.
  - [arXiv](https://arxiv.org/abs/1811.07643v1); [PDF](https://homepages.dcc.ufmg.br/~mtov/pub/2018-jss-github-stars.pdf)
- About 75% of surveyed developers say they consider star counts crucial when evaluating GitHub projects. This comes from a summary of the Borges & Valente survey and should be checked against the PDF. — [emergentmind summary](https://emergentmind.com/papers/1811.07643); [ar5iv](https://ar5iv.labs.arxiv.org/html/1811.07643)
- The JSS paper describes "a huge bump in stars" that came from Hacker News coverage, which other news sites then picked up. — [arXiv html](https://arxiv.org/html/1811.07643.pdf)
- **Borges, Hora & Valente, ICSME 2016 ("Understanding the Factors that Impact the Popularity of GitHub Repositories"):**
  - The study covers 2,500 repos and looks at factors such as programming language and application domain.
  - Stars and forks are correlated (rho = 0.549). Contributors and commits show weaker links.
  - Repos tend to get more stars right after their public release, and growth then levels off.
  - Repos the authors tracked that got attention elsewhere were mostly on Hacker News.
  - [PDF](https://homepages.dcc.ufmg.br/~mtov/pub/2016-icsme.pdf); [slides](https://speakerdeck.com/aserg_ufmg/understanding-the-factors-that-impact-the-popularity-of-github-repositories-icsme-2016)
- Growth-pattern classification: one source reports slow growth for 65.7% of repos and viral growth for only 1.6%. The search summary did not say which paper these figures come from (ICSME 2016 or JSS 2018), so verify the attribution. Reported median stars were 3,622 for organization-owned repos and 3,298 for user-owned repos. — [ICSME PDF](https://homepages.dcc.ufmg.br/~mtov/pub/2016-icsme.pdf)
- Follow-up work exists on predicting popularity: "Predicting the Popularity of GitHub Repositories" by Borges, Hora & Valente. — [arXiv 1607.04342](https://arxiv.org/pdf/1607.04342)
- **Kraishan, "Launch-Day Diffusion: Tracking Hacker News Impact on GitHub Stars for AI Tools" (arXiv 2511.04453, Nov 2025, single-author preprint, Texas Tech):**
  - Sample: 138 HN-to-GitHub pairs of AI/LLM repos from 2024-2025 (137 usable star series). Mean baseline was 1,247 stars.
  - Mean star gains after HN exposure were +121.1 at 24h, +188.7 at 48h and +288.5 at 7 days.
  - Method: OLS with robust standard errors, controlling for baseline stars, HN score, repo age, title length and posting day.
  - Posting timing was a key factor. After controls, the "Show HN" tag showed no statistical advantage.
  - A secondary source reports that launches posted 12:00-17:00 UTC gained about 200 more stars than off-peak launches. The project README makes a similar claim of about 200 stars. I could not confirm the exact window or the R² = 0.48 in the paper text.
  - [arXiv](https://arxiv.org/abs/2511.04453v1); [html](https://arxiv.org/html/2511.04453v1); [repo](https://github.com/obadaKraishan/Launch-Day-Diffusion); [review](https://www.themoonlight.io/review/launch-day-diffusion-tracking-hacker-news-impact-on-github-stars-for-ai-tools)
- **"Social Media Reactions to Open Source Promotions" (arXiv 2506.12643):** analyzed 2,195 HN stories and 1,814 associated GitHub repos, and found a significant increase in forks, stars and contributors after a repo was shared on HN. Only the abstract-level claim was retrieved. — [arXiv](https://arxiv.org/html/2506.12643v1)
- **"Show HN by the Numbers" (Daniel King blog, 23 Apr 2026):** practitioner analysis, not peer-reviewed. [Blog](https://danfking.github.io/blog/2026/04/23/show-hn-by-the-numbers/); secondary write-up of the correlations at [scout7](https://scout7.ai/content/show-hn-metrics)
  - Scraped 188,085 Show HN posts and cross-referenced the top 500 with their star histories (491 posts behind the star numbers).
  - The median Show HN scores 2 points.
  - The half-life of a Show HN is 24 hours, and about 92% of the star impact is over after 48 hours.
  - For successful posts (258+ points), stars went from 0.4 per day before posting to 509 on Day 1, then dropped to 40 on Day 2.
  - Doubling the HN score does not double the GitHub impact. Comments barely predict stars (r = 0.10), and upvotes do better (r = 0.29).
- **"Show HN by the Numbers: 46,138 posts in 12 months" (codetrendy):** timing mattered less than the title and the crowd. It suggests posting around 15:00 UTC, on a Sunday or Monday if you have the choice, and cautions that the weekday gap is "a hint". — [codetrendy](https://codetrendy.com/blog/show-hn-data-study)
- **Fake stars (He et al., arXiv 2412.13459):**
  - v1, Dec 2024, "4.5 Million (Suspected) Fake Stars in GitHub": StarScout analyzed 2019-2024 event data. Before cleaning it found 4.53M fake stars in 22,915 repos from 1.32M accounts. After filtering it found 3.1M fake stars from 278K accounts across 15,835 repos.
  - 2024 saw a two-orders-of-magnitude increase. In July 2024, fake-star campaigns were detected for 15.84% of repos with 50 or more stars that month.
  - Most affected repos were short-lived phishing or malware repos.
  - v2 retitled the paper "Six Million (Suspected) Fake Stars on GitHub": 6.0M fake stars in 18,617 repos (Jul 2019-Dec 2024).
  - [v1](https://arxiv.org/html/2412.13459v1); [v2](https://arxiv.org/html/2412.13459v2); [CMU news](https://www.cs.cmu.edu/news/2025/fake-github-stars); [heise](https://heise.de/-10223665)
- Practitioner claim (vendor blog, no methodology): a front-page Show HN drives 500-2,000 stars for OSS tools. A separate anecdote reports 500+ stars in 24 hours after a top-of-HN launch. — [dev.to guide](https://dev.to/iris1031/how-to-launch-on-hacker-news-the-show-hn-guide-real-data-461e); [dev.to anecdote](https://dev.to/bobsingor/how-i-got-500-stars-in-24-hours-on-my-first-public-github-repo-1afg)
- Practitioner claim: a front-page HN or Product Hunt launch decays within about 72 hours. Reddit can convert better when the post reads as genuine participation rather than promotion. — [infrasity](https://www.infrasity.com/blog/how-to-get-github-stars) / [dev.to levers](https://dev.to/iris1031/github-star-growth-9-levers-that-compound-in-2026-15d) (search summary did not say which of these two said it)
- Documented cross-channel cascade (tldr-pages): after Chinese tech publications promoted it, the repo reached 2,700+ stars, with about 700 gained in one week, and hit the HN front page the next day. — [Wikipedia: TLDR Pages](https://en.wikipedia.org/wiki/TLDR_Pages)
- Another practitioner case study on the HN effect: [BookStack "Reaching 9000 Stars & The Effects of Hacker News"](https://www.bookstackapp.com/blog/9000-stars-and-the-effects-of-hacker-news/). Only the title was retrieved, not its figures.

### Inferences
- For a 100-star goal, one successful HN front-page appearance is roughly sufficient on its own. The mean in Kraishan's sample was about 289 stars in 7 days, though that sample is AI tools with a 1,247-star mean baseline, so a niche pytest tool from a fresh repo will likely get less. The median Show HN (2 points) yields almost nothing, so plan for multiple shots rather than one launch: Show HN, a later blog post or technical write-up submitted as a regular story, r/Python, Python Weekly/PyCoder's Weekly, and X/Bluesky/Mastodon.
- Because about 92% of the HN star impact lands within 48 hours, the repo must be "conversion-ready" at the moment of posting: README, zero-install command and demo GIF all done. Polishing afterward wastes the spike.
- Organization-owned repos get somewhat more stars. If there is a credible org (company, lab, or a "pytest-dev"-adjacent home), publishing there may help. The effect size in the medians above is modest.
- Fake-star scrutiny (15.84% of repos with 50+ stars in the July 2024 peak month) means a sudden unexplained spike can draw suspicion. Organic, traceable launch events (an HN thread, a blog post) are also a credibility asset.
- Star counts track forks. Making the project easy to fork and extend (plugins, clear CONTRIBUTING.md) is consistent with the studies, though causality is not established.

### Gaps
- Could not access the full Borges & Valente text to quote exact survey N and the percentage breakdown of starring motivations (e.g., "show appreciation" vs. "bookmark"). arxiv.org and the fetch tool were blocked.
- Could not retrieve the King blog's title-feature and time-of-day findings.
- No study found that is specific to Python testing tools or to niche dev tools with a small baseline. All quantified HN-bump studies are either general or AI-tool-specific.

## 2. Case studies: how did fast-growing Python/dev tools and AI-agent-wave tools launch?

### Takeaway
The best-documented Python success (ruff) launched with a single, measurable, falsifiable claim: "10-100x faster", with "lints all of CPython in <500ms" and a one-line `pip install`. That headline benchmark is still in its README. I could not retrieve HN point counts or early star curves for ruff, uv, rich, mutmut, cargo-mutants, Aider, repomix or llm because the HN and GitHub APIs were blocked. Available numbers are the current or recent star counts listed below.

### Cited Findings
- **ruff** (Aug 2022): Charlie Marsh's launch tweet read: "Python tooling could be much, much faster. To prove it, I'm releasing ruff, an extremely fast Python linter, written in Rust. ruff is 10-100x faster than existing solutions. It lints the entire CPython codebase in < 500ms. Try it! (`pip install ruff`)". — [X post](https://x.com/charliermarsh/status/1564674602537816064)
- Ruff was created in August 2022 as a side project to learn Rust. — [Pynions guide](https://pynions.com/ruff-python)
- Accel's investor account says users ran ruff and it finished so fast, 10-100x faster than anything they had used, that they thought something was broken. — [Accel](https://www.accel.com/news/astral-how-a-side-project-changed-python-tooling)
- Ruff's README still leads with "10-100x faster than existing linters (like Flake8) and formatters (like Black)". The 2023 formatter announcement claimed more than 30x faster than Black and more than 99.9% compatibility. — [ruff README](https://github.com/charliermarsh/ruff/blob/main/README.md?plain=1); [Talk Python #400](https://talkpython.fm/episodes/show/400/ruff-the-fast-rust-based-python-linter#transcript-section)
- **uv**: 80,660 stars around 10 Mar 2026 (ecosyste.ms), and 83.2k stars with global rank #146 on 14 Apr 2026 (star-history). — [star-history](https://star-history.com/astral-sh/uv); [ecosyste.ms](https://summary.ecosyste.ms/projects/368195)
- Astral (uv/ruff/ty) announced it was joining OpenAI. The date was not captured in the search result. — [discuss.python.org](https://discuss.python.org/t/openai-to-acquire-astral/106605)
- **Repomix** (AI-context packing tool, created July 2024):
  - About 26,188 stars and about 255k npm downloads per month as of June 2026. Stars grew from 22.4k to 26.2k between March and June 2026.
  - Another source reports 29,809 stars on 10 Dec 2026.
  - These figures come from third-party research and comparison pages. — [rywalker research](https://rywalker.com/research/repomix); [xerj comparison](https://xerj.org/compare/repomix-alternatives-2026)
- **mutmut** (main Python mutation tester): its author has argued on HN that mutation testing has lower cognitive overhead than property-based testing, and described a "mutation schemata" prototype running 10-100x faster than mutmut's then-current approach. — [HN comment](https://news.ycombinator.com/item?id=39903359)
- mutmut 3.6.0 added finer scoping and correctness fixes. — [mutating.tech digest, June 2026](https://mutating.tech/blog/the-mutation-testing-digest-for-june-2026/)
- **cargo-mutants** (Rust): described as finding functions whose bodies could be replaced without failing any tests. A 2026 guide credits it with zero configuration and per-PR diff scoping. — [cargo-mutants mirror](https://github.com/yining/cargo-mutants); [teliaz 2026 guide](https://blog.teliaz.com/2026/10/16/mutation-testing-in-2026-stop-trusting-coverage-start-killing-mutants/)
- An awesome-mutation-testing list exists and is a natural listing target. — [theofidry/awesome-mutation-testing](https://github.com/theofidry/awesome-mutation-testing)
- **Claude Code plugin/skill ecosystem (2026):**
  - There is no single official "skills marketplace". A marketplace is any git repo with `.claude-plugin/marketplace.json`.
  - Installation takes two steps: `/plugin marketplace add <owner/repo>`, then `/plugin install <name>@<marketplace>`.
  - Anthropic's `anthropics/skills` repo is itself installable as a marketplace.
  - Third-party catalogs self-report 425+ plugins / 2,810+ skills, and about 2,716 skills across 428 plugins. These counts are unverified.
  - [Skillwright](https://skillwright.app/blog/claude-skills-marketplace); [anthropics/skills](https://github.com/anthropics/skills); [Tons of Skills](https://tonsofskills.com/); [matthewswong guide](https://www.matthewswong.com/en/blog/claude-code-plugins-marketplace-guide/)

### Inferences
- The ruff pattern transfers directly to test-reducer. Lead with one hard, reproducible number on a famous codebase, for example "Removed N% of tests from <well-known OSS project> with 0 mutation-score loss; suite runs X% faster". Pair it with a one-line install/run command. The "it's so fast people thought it was broken" story shows a verifiable headline number does the marketing.
- Mutation-testing tools are a small niche, and no viral HN launch for mutmut or cargo-mutants surfaced in search. That suggests "mutation testing" by itself is not a strong hook. The hooks with momentum in 2025-2026 are AI-agent-related. "AI agents bloat your test suite; this prunes it safely" ties a niche technique to a hot problem. (This is an inference: I found no source quantifying agent-generated test bloat.)
- Claude Code plugin marketplaces cost little to create (a JSON file in a repo). Shipping a `/reduce-tests` skill or plugin plus an MCP server is a cheap extra distribution surface and gives a second launch moment ("now as a Claude Code plugin"). The catalogs are crowded (2,700+ skills), so listing alone is unlikely to drive stars without a launch post.

### Gaps
- HN point and comment counts for the launches of ruff, uv, rich, Aider, repomix, llm (Simon Willison), mutmut, cargo-mutants and Stryker could not be retrieved, because hn.algolia.com was blocked and search did not surface the threads. Recommended manual check: `https://hn.algolia.com/?q=ruff&type=story` etc.
- Current star counts for ruff, rich, mutmut, cargo-mutants, Stryker, Aider and llm could not be retrieved, because the GitHub API was blocked for this session.
- No source found on Aider's or llm's launch channels or early star curves.
- No source found quantifying "AI agents write redundant tests". This is a key claim for positioning that needs separate evidence.

## 3. README, packaging and distribution-channel best practices

### Takeaway
Correlational studies find that README quality is positively associated with stars: organized, up-to-date content, GitHub-recommended sections, external links, contribution guidelines and team details. The correlations are weak to moderate, and no study I found isolates the effect of GIFs or badges. The working playbook is ruff-style: a headline number, a one-line install, then listing on the relevant awesome-lists and packaging for every tool surface (PyPI, pre-commit, GitHub Action, Claude Code plugin/MCP).

### Cited Findings
- A study of 5,000 repos found README quality (proper organization, up-to-date content) is positively correlated with popularity. — [JSS 2023, Peter Tse-Hsun Chen et al.](https://petertsehsun.github.io/papers/jss_2023_readme.pdf)
- A study of 2,000 repos across ten languages found that external reference links, contribution guidelines and team details in READMEs were positively and strongly associated with popularity and community size. — [arXiv 2206.10772](https://arxiv.org/pdf/2206.10772)
- Java repos whose READMEs contain GitHub-recommended sections receive more stars, and most READMEs do not follow GitHub's guidelines. — [IST 2022, ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0950584922000775)
- Caveat: an installation-instructions study notes these README-popularity correlations are relatively weak and that other factors contribute. — [arXiv 2312.03250](https://arxiv.org/pdf/2312.03250)
- At least one study relates README features (length, code blocks, images, external links) to popularity. I could not retrieve its specific results on images or badges. — cited within [arXiv 2312.03250](https://arxiv.org/pdf/2312.03250)
- A one-line install appears in the canonical launch example: ruff's launch tweet included `pip install ruff` inline. — [X post](https://x.com/charliermarsh/status/1564674602537816064)
- Awesome-lists relevant to mutation testing exist, e.g. [awesome-mutation-testing](https://github.com/theofidry/awesome-mutation-testing).
- Claude Code plugin distribution needs only a repo with `.claude-plugin/marketplace.json`, installed via `/plugin marketplace add`. — [Skillwright](https://skillwright.app/blog/claude-skills-marketplace)

### Inferences
README checklist for test-reducer. These are evidence-informed but not individually proven to drive stars:
  1. One-sentence value prop plus a headline number in the first screen. Example: "Deletes redundant pytest tests without lowering mutation score. On <project>: 1,240 → 610 tests, 0 mutants lost, CI 2.1x faster."
  2. A zero-install command first, e.g. `uvx test-reducer --dry-run` or `pipx run test-reducer`, then `pip install`. This follows ruff's inline-install pattern and Astral's uvx adoption. (No study measured uvx specifically.)
  3. An asciinema recording or GIF showing the dry-run report and diff. I found no study quantifying the GIF effect, so this is practitioner convention.
  4. A before/after table on 2-3 well-known OSS repos, with reproducible commands.
  5. A comparison table against mutmut, cosmic-ray, pytest-testmon and coverage-based test selection.
  6. A "How it works" section and a "Safety" section (see Q5).
  7. CONTRIBUTING.md, external links and named maintainers. These are the features the 2,000-repo study found positively associated with stars.
- Distribution surfaces to ship at or soon after launch:
  - PyPI with good classifiers and keywords, including "pytest", "mutation testing", "test suite minimization" and "flaky".
  - The Framework :: Pytest classifier, so it appears in pytest's plugin list. pytest auto-lists PyPI packages named `pytest-*`, so consider naming the plugin `pytest-reducer` or offering a `pytest-test-reducer` shim. This is based on prior knowledge of pytest's plugin-list convention and was not verified this session.
  - A pre-commit hook in report-only mode, and a GitHub Action that comments on PRs with "tests that add no mutation-kill value".
  - A Claude Code plugin/skill and an MCP server, so coding agents can call "prune redundant tests I just wrote".
  - GitHub topics: pytest, mutation-testing, testing, test-minimization, ai-agents, claude-code.
  - PRs to awesome-mutation-testing, awesome-pytest and awesome-python. awesome-python has strict inclusion bars, so it is a later target.
- Each new surface (GitHub Action, Claude plugin, a benchmark blog post) is a separate legitimate launch moment. This matters because HN and social impact decays within about 48-72 hours.

### Gaps
- No empirical source found that isolates the star impact of hero GIFs, badges, `uvx`/`pipx run` instructions, GitHub Marketplace listings or pre-commit hooks. These remain practitioner wisdom.
- Could not verify inclusion criteria or current status of awesome-pytest and awesome-python, or the star counts of these lists (GitHub API blocked).
- No data on how many installs or stars come from Claude Code plugin marketplaces or MCP registries.

## 4. Show HN success factors (titles, timing, examples for testing tools)

### Takeaway
Timing measurably matters. Kraishan reports about +200 stars for 12:00-17:00 UTC launches vs. off-peak, and the 46K-post study suggests around 15:00 UTC, Sunday or Monday. The "Show HN" tag itself shows no statistical advantage after controls. Most Show HN posts flop (median 2 points), and star impact is front-loaded within 24-48 hours. I could not retrieve specific Show HN examples or point counts for testing or mutation tools.

### Cited Findings
- Timing:
  - Kraishan's study finds posting timing a key factor, with a 12:00-17:00 UTC window about 200 stars better than off-peak. The exact window comes via a secondary source. — [arXiv 2511.04453](https://arxiv.org/abs/2511.04453v1); [awiser](https://awiser.co/growth/show-hn-launch)
  - The 46,138-post study says timing matters less than the title and the crowd, and suggests around 15:00 UTC on Sunday or Monday "as a hint". — [codetrendy](https://codetrendy.com/blog/show-hn-data-study)
- The "Show HN" tag has no statistical advantage after controls. — [arXiv 2511.04453](https://arxiv.org/abs/2511.04453v1)
- The median Show HN scores 2 points. The 24h half-life and about 92% of star impact within 48h mean posts at 258+ points averaged 509 stars on Day 1 vs. 40 on Day 2. — [King 2026](https://danfking.github.io/blog/2026/04/23/show-hn-by-the-numbers/)
- Upvotes are a moderate predictor of stars (r = 0.29), and comments are a weak one (r = 0.10). — [scout7](https://scout7.ai/content/show-hn-metrics)
- HN discussion on mutation testing does happen inside threads on adjacent topics. For example, the mutmut author commented in a property-based-testing thread. — [HN item 39903359](https://news.ycombinator.com/item?id=39903359)

### Inferences
- Title formula: state what it is, plus a concrete number, with no hype. Examples:
  - "Show HN: Test-reducer – delete redundant pytest tests using mutation testing"
  - "Show HN: I deleted 48% of a project's tests without losing a single killed mutant"
  The ruff tweet shows the power of a falsifiable number. HN audiences historically reward technical, modest framing (practitioner convention, not measured here).
- Post Tuesday through Sunday or Monday, around 15:00 UTC (morning US Eastern), with the author online to answer comments for the first 3-4 hours. Comments do not predict stars well, but upvotes do, and early engagement drives ranking.
- Because the Show HN tag adds no measurable advantage, a strong technical blog post as a regular submission is an equally valid, second, non-duplicate shot. Example: "What mutation testing revealed about AI-written test suites", with data across 20 repos.
- Expect a niche Python testing tool to land below the 121/189/289 averages from the AI-tool sample. Reaching 100 stars in 3 months likely requires 2-3 distinct launch moments (HN + r/Python + newsletter/podcast or Claude-plugin angle), not one.

### Gaps
- Specific Show HN posts for pytest plugins and mutation-testing tools (mutmut, cosmic-ray, cargo-mutants, Stryker) with points and dates could not be retrieved. hn.algolia.com was blocked and search did not surface them.
- No title-feature analysis retrieved (e.g., the effect of numbers, "I built", or length on score).
- No Reddit (r/Python, r/programming) launch data with upvote-to-star conversion found.

## 5. What makes developers trust a tool that deletes code or tests?

### Takeaway
The strongest precedent is ruff's "safe vs. unsafe fixes" design (v0.1.0, 2023). Only behavior-preserving fixes apply by default. Meaning-changing fixes need an explicit `--unsafe-fixes` flag, are excluded from IDE "Fix all", and must be applied one at a time. Ruff adopted this explicitly to increase user confidence. Users still report keeping unsafe fixes out of CI after surprises. Test-reducer should be report-only by default, gate deletion behind an explicit flag, and explain every proposed removal.

### Cited Findings
- **Ruff v0.1.0:**
  - Ruff distinguishes the two classes: safe fixes retain the code's meaning and intent, while unsafe fixes could change its meaning.
  - Before v0.1.0, fix safety was only an internal note. Making safe-only the default was meant "to increase confidence when applying fixes and highlight fixes that need additional review".
  - `--fix` and `--fix-only` require `--unsafe-fixes` to apply unsafe fixes.
  - [Astral blog](https://astral.sh/blog/ruff-v0.1.0); [ruff PR #7769](https://github.com/astral-sh/ruff/pull/7769)
- In the IDE, unsafe fixes are no longer applied by "Fix all". They can only be applied individually via "Quick fix", which allows each fix to be reviewed. — [Astral blog](https://astral.sh/blog/ruff-v0.1.0)
- Safety is configurable per rule (`extend-safe-fixes`, `extend-unsafe-fixes`). — [Astral blog](https://astral.sh/blog/ruff-v0.1.0)
- Friction: ruff's team acknowledged that requiring per-rule opt-in reduced exposure of new rules and was tedious. A user reports a run with unsafe fixes removed debugging variables, so they avoid the flag in CI. Guides advise reviewing unsafe fixes before committing. — [Astral blog](https://astral.sh/blog/ruff-v0.1.0); [dev.to Ruff 0.17.5 notes](https://dev.to/hleliofficiel/ruff-0175-and-0176-new-preview-rules-autofix-bug-fixes-and-what-to-check-4dlb); [Ruff guide](https://pydevtools.com/handbook/explanation/ruff-complete-guide/)
- cargo-mutants is credited with zero configuration and per-PR diff scoping. Scoping to the diff limits blast radius and runtime. — [teliaz 2026](https://blog.teliaz.com/2026/10/16/mutation-testing-in-2026-stop-trusting-coverage-start-killing-mutants/)
- mutmut writes mutants to disk and tracks which tests kill which mutants, so reruns only retest affected mutants. This kind of traceable, cached evidence is what a reducer can show users as justification. — [teliaz 2026](https://blog.teliaz.com/2026/10/16/mutation-testing-in-2026-stop-trusting-coverage-start-killing-mutants/)

### Inferences
Trust design for test-reducer, modeled on ruff's safe/unsafe split:
  1. **Report-only by default.** `test-reducer` prints a ranked list, and `--apply` is required to modify files. Optionally split "safe" removals (test is fully subsumed: every mutant it kills is killed by another test, and coverage is unchanged) from "review" removals (subsumed by mutants but uniquely covers lines, branches or assertions).
  2. **Per-test explanation.** For each candidate, say "Kills mutants {M12, M40}; both also killed by test_x, test_y. Unique lines covered: none. Runtime: 1.8s." This is the analogue of ruff's per-fix review.
  3. **Diffs and reversibility.** Emit a unified diff or patch file. Prefer marking tests with `@pytest.mark.redundant` or moving them to a quarantine directory over hard deletion. Work on a git branch and refuse to run on a dirty tree without `--force`.
  4. **Guardrails beyond mutants.** Never auto-remove tests with unique coverage, regression-issue references (e.g., names containing "regression" or "issue_123"), or `xfail`/skip semantics. Keep a minimum-redundancy option (keep k ≥ 2 killers per mutant).
  5. **CI mode = comment, not delete.** A GitHub Action or pre-commit hook that only reports, mirroring users' preference not to run unsafe fixes in CI.
  6. **Diff scoping** (cargo-mutants-style): `--since main` limits analysis to tests touched in a PR. This is ideal for "prune what the AI agent just wrote" and keeps runtime low.
  7. **Show the proof in the README.** Before/after mutation score, coverage and runtime on real projects. Explicitly state the limits: mutation-equivalence and operator coverage mean "redundant w.r.t. these mutants", not "provably useless".
- The ruff experience also warns that over-gating (per-rule opt-in) reduced exposure of new features. Keep the safe path to one flag (`--apply`) rather than many per-category opt-ins.

### Gaps
- Not researched due to tool-call limits: trust patterns in other deletion tools (vulture's confidence scores, Knip, deptry, autoflake), and academic surveys of developer attitudes toward automated test removal or test-suite minimization.
- No user-study data found on whether "dry-run by default" measurably increases adoption, as opposed to being expected hygiene.
