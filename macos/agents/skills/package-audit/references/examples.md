# Examples of useful evidence

## Patterns from a real audit

These come from an audit of [dsprrr](https://github.com/JamesHWade/dsprrr). Each linked issue has the details. Look for the same kind of evidence, not the same defects.

- **Count with something the code doesn't control.** An optimizer reported two requests under a two-call cap, while a fake provider counted four. Checking the budget against the optimizer's own counter would have missed it. ([Issue 314](https://github.com/JamesHWade/dsprrr/issues/314))
- **Compare what callers rely on, not how it's stored.** Two cache tests failed with a development dependency, although the parsed content, fingerprints and request counts all matched. A useful test compares the original with the replay and with an independently expected value, so it fails on real data loss and passes on an equivalent representation. ([Issue 332](https://github.com/JamesHWade/dsprrr/issues/332))
- **Report a build and a type check separately.** The bundle was reproducible, but strict TypeScript failed from the same lockfile. ([Issue 331](https://github.com/JamesHWade/dsprrr/issues/331))
- **Say exactly what a CI result covers.** A failure in a local fixture doesn't show that GitHub requires the check. A passing run on the top layer of a stack doesn't cover the layers below. Read the workflow events and rulesets. ([Issue 333](https://github.com/JamesHWade/dsprrr/issues/333))

## Durable evidence

- [Google engineering review guidance](https://google.github.io/eng-practices/review/reviewer/looking-for): review design, functionality, complexity, naming, tests, documentation and context. Metrics should focus inspection, not replace judgment.
- [Practical Mutation Testing at Scale](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/) and [Productive Coverage](https://research.google/pubs/productive-coverage-improving-the-actionability-of-code-coverage/): narrow feedback to actionable changed risks, rather than maximizing counts.
- [Google AutoCommenter](https://research.google/pubs/ai-assisted-assessment-of-coding-practices-in-industrial-code-review/): useful evidence for contextual automated code review; keep deterministic checks separate from advisory model findings.
- [GitHub ReviewBench](https://github.com/review-bench/ReviewBench) and [OpenAI custom review rules](https://developers.openai.com/blog/custom-code-review-rules-for-codex): current examples of evaluating review agents and expressing scoped policy. Benchmarks are not proof of real-repository precision.

Research and tooling change. Before recommending or adopting a new tool, verify its current primary documentation, version, licensing, output semantics and compatibility with this repo. Evaluate it against a deliberate fault and a harmless change before requiring it.
