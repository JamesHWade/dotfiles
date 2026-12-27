---
name: package-audit
description: Audit a repository's code health, architecture, language conventions, test effectiveness, and verification evidence. Use for a recurring package check, a repository-wide or diff-scoped audit, or when asked whether tests earn their keep. Not for ordinary implementation or a request to run one known check.
---

# Package audit

Find a small number of consequential, demonstrable improvements. A passing lint run, high coverage, low line count, or clean bundle is not proof of correctness. Start with the repository's own contracts and conventions.

## Scope and evidence

1. Establish repository, exact HEAD and comparison ref (if relevant), dirty or untracked scope, language/runtime versions, lockfiles, public interfaces, and existing CI/test scripts. Read project instructions first. For a stack, record the actual comparison base and top; distinguish existing debt from a new regression. Do not switch or reset someone's working tree.
2. Choose a mode:
   - **Quick** (initial target: 2 minutes): changed behavior, configured fast gates, focused regression tests; surface the most important evidence.
   - **Periodic** (initial target: 15 minutes): inspect a risk-ranked slice of modules, existing CI, test quality and architecture. Compare with the previous audit. Rotate through neglected areas rather than repeatedly scanning the same files.
   - **Deep**: for explicitly requested review, examine history, representative public contracts, and selective mutation or fault injection. Agree a budget for expensive work.
3. Use [language checks](references/languages.md) to select native commands. Run only the checks appropriate for the scope and available dependencies. Use a disposable checkout or scratch output when commands build, cache, write fixtures, or mutate data. No network, installs, live provider calls, production services, unapproved data transfers, or repository mutations by default. Never execute unknown scripts merely because a manifest names them; inspect their behavior and run the safe, authorized subset.
4. Read or invoke the current installed versions of relevant specialist skills: `r-package-development`, `r-testthat`, `r-tidyverse-style` and `review-testing` if present; `codebase-design` or `improve-codebase-architecture` for architecture. Resolve by name through the agent's skill discovery (or inspect the installed SKILL.md). Respect project-local precedence. Missing skills are optional: use the primary references, state the gap, and continue without installing. Do not copy their instructions into this skill.

## What to examine

- **Contracts and composition.** Follow a real call from public entry point to side effect and back. Find inappropriate coupling, hidden state, duplicated responsibility, failure/cancellation semantics, data shape/units, and interfaces that require callers to coordinate internals. Prefer a deeper, coherent module behind a narrow public contract. Identify a concrete caller or change that would improve. File length, cyclomatic complexity, churn and fan-in are search signals, not defects or arbitrary gates.
- **Idioms.** Use established project style and ecosystem conventions. In R, prefer tidyverse/r-lib patterns when they improve clarity, vector semantics or consistent errors; simple base R is fine. Don't add dependencies or rewrite working code solely to satisfy a style preference.
- **Tests that earn their keep.** Pick a behavior and ask what plausible mistake a test would detect, then whether a harmless refactor would leave it passing. Look for independently computed expectations, boundary and negative cases, deterministic fixtures, side-effect accounting, and meaningful assertions at the public interface. Check skips, mocked paths and coverage of changed behavior. A test that only restates implementation, asserts mock internals without a useful contract, or passes on two identical wrong values deserves scrutiny. Keep purposeful unit tests for difficult pure logic.
- **Verification.** Reproduce a suspected regression against the appropriate baseline when practical. Build, type checking, behavioral testing and packaging are distinct results. Use exact dependency versions and an independent witness where the code under test reports its own success. A skipped or unavailable backend is not a pass. If a mutator is used, choose plausible changed-risk faults; distinguish killed, survived, errored, equivalent and uncovered mutants. Do not compare mutation scores across tools as though they share a denominator.
- **Review evidence.** Use model judgment to explain why evidence matters, not as the only gate. An unverified concern is a hypothesis. Reuse an existing issue or PR when it covers the same defect. Prioritize by likely impact, evidence strength, and effort, not count of findings.

## Deliver

Use [the report format](references/report.md). Report at most three high-value actions in the executive summary, with additional supported observations in the detailed report if requested. Include exact commands, revisions, version information, scope, and check outcomes; separate executed results, author-reported results and static inspection. Show what changed since the last audit. A clean audit is a valid result.

Default to report-only. Do not refactor, weaken tests, change CI or dependencies, file issues, run paid services, or post review comments unless requested. Store audit artifacts in an approved location, not an automatically committed folder. When asked to set up a cadence, propose a quick local check, weekly rotating audit and targeted deeper audit after risky changes; measure usefulness for four weeks before adding gates. Review the [public worked example and evidence](references/examples.md) when calibrating the first run.
