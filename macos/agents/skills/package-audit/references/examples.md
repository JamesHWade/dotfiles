# Worked example and research

## Public dsprrr audit, December 27, 2026

Use this as an example of evidence quality, not instructions to repeat the audit or presume the fixes are merged. Check current issue/PR state when acting.

- [Issue 314](https://github.com/JamesHWade/dsprrr/issues/314): a fake provider independently counted four requests when the optimizer reported two under a two-call cap. Testing the budget against its own counter would miss the defect. [PR 338](https://github.com/JamesHWade/dsprrr/pull/338) proposes accounting for physical attempts and no-turn failures. Acceptance: the independent counter demonstrates the cap, including fallback, cache replay and failed attempt boundaries.
- [Issue 332](https://github.com/JamesHWade/dsprrr/issues/332): two cache assertions failed on baseline 7159b505 and stack e7b3fcd5 with ellmer dev ce55a47, but the issue reports equivalent parsed content, fingerprints and request counts. The stable dependency passed. [PR 336](https://github.com/JamesHWade/dsprrr/pull/336) proposes comparing the actual original and replay plus an independently expected value. Acceptance: genuine data loss fails; equivalent representations pass without changing storage.
- [Issue 331](https://github.com/JamesHWade/dsprrr/issues/331): the author reproduced identical shipped esbuild assets, but strict TypeScript failed from the same lockfile. [PR 347](https://github.com/JamesHWade/dsprrr/pull/347) proposes a separate type check. Acceptance: type check and production build succeed separately, and recorded behavior is correct.
- [Issue 333](https://github.com/JamesHWade/dsprrr/issues/333) and [PR 348](https://github.com/JamesHWade/dsprrr/pull/348): reduce repeated stack CI while retaining meaningful tests at every layer. A local failure in a test fixture does not prove GitHub requires that check for merging; a top-layer workflow run cannot prove its middle-layer branch. Check actual workflow events and rulesets after adoption.

At the recorded date these were open proposals. The observations are from issue/PR reports, not independently rerun here.

## Durable evidence

- [Google engineering review guidance](https://google.github.io/eng-practices/review/reviewer/looking-for): review design, functionality, complexity, naming, tests, documentation and context. Metrics should focus inspection, not replace judgment.
- [Practical Mutation Testing at Scale](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/) and [Productive Coverage](https://research.google/pubs/productive-coverage-improving-the-actionability-of-code-coverage/): narrow feedback to actionable changed risks, rather than maximizing counts.
- [Google AutoCommenter](https://research.google/pubs/ai-assisted-assessment-of-coding-practices-in-industrial-code-review/): useful evidence for contextual automated code review; keep deterministic checks separate from advisory model findings.
- [GitHub ReviewBench](https://github.com/review-bench/ReviewBench) and [OpenAI custom review rules](https://developers.openai.com/blog/custom-code-review-rules-for-codex): current examples of evaluating review agents and expressing scoped policy. Benchmarks are not proof of real-repository precision.

Research and tooling change. Before recommending or adopting a new tool, verify its current primary documentation, version, licensing, output semantics and compatibility with this repo. Evaluate it against a deliberate fault and a harmless change before requiring it.
