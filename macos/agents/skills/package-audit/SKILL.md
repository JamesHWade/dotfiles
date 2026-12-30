---
name: package-audit
description: Audit a repository's code health, architecture, language conventions, test effectiveness, and verification evidence. Use for a recurring package check, a repository-wide or diff-scoped audit, or when asked whether tests earn their keep. Not for ordinary implementation or a request to run one known check.
---

# Package audit

Find a small number of consequential, demonstrable improvements. A passing lint run, high coverage, low line count, or clean bundle is not proof of correctness. Start with the repository's own contracts and conventions.

## Scope and evidence

1. Read project instructions. Record the repository, HEAD, local changes, comparison base, runtime versions, lockfiles, public interfaces and test commands. For a stack, identify the actual base and top. Leave the working tree in place.
2. Honor a requested revision or offline scope. Otherwise check the current upstream revision for each repository. Use a read-only host lookup or `git ls-remote --symref <remote> HEAD` against the canonical remote. For a branch or PR, check its actual head and base. If the checkout differs, inspect the relevant upstream files or diff before calling a finding current. When access is unavailable, continue locally and label the revision and limitation.
3. Choose a mode.
   - **Quick** (initial target: 2 minutes): changed behavior, configured fast gates, focused regression tests; surface the most important evidence.
   - **Periodic** (initial target: 15 minutes): inspect a risk-ranked slice of modules, existing CI, test quality and architecture. Compare with the previous audit. Rotate through neglected areas rather than repeatedly scanning the same files.
   - **Deep**: for explicitly requested review, examine history, representative public contracts, and selective mutation or fault injection. Agree a budget for expensive work.
4. Use [language checks](references/languages.md) to select native commands. Inspect scripts before running them. Routine read-only checks of upstream code, CI, issues and PRs need no separate approval. Keep tests offline by default. Use available dependencies and scratch space for generated files. Leave installs, live provider calls, production access, uploads and repository changes to explicit requests.
5. Use the installed `r-package-development` and `r-testthat` skills for R and `codebase-design` for architecture when relevant. Respect project-local precedence. If a skill is missing, use the primary references and continue without installing it.

## What to examine

- **Contracts and composition.** Follow a real call from public entry point to side effect and back. Find inappropriate coupling, hidden state, duplicated responsibility, failure/cancellation semantics, data shape/units, and interfaces that require callers to coordinate internals. Prefer a deeper, coherent module behind a narrow public contract. Identify a concrete caller or change that would improve. File length, cyclomatic complexity, churn and fan-in are search signals, not defects or arbitrary gates.
- **Idioms.** Use established project style and ecosystem conventions. In R, prefer tidyverse/r-lib patterns when they improve clarity, vector semantics or consistent errors; simple base R is fine. Don't add dependencies or rewrite working code solely to satisfy a style preference.
- **Tests that earn their keep.** Pick a behavior and ask what plausible mistake a test would detect, then whether a harmless refactor would leave it passing. Look for independently computed expectations, boundary and negative cases, deterministic fixtures, side-effect accounting, and meaningful assertions at the public interface. Check skips, mocked paths and coverage of changed behavior. A test that only restates implementation, asserts mock internals without a useful contract, or passes on two identical wrong values deserves scrutiny. Keep purposeful unit tests for difficult pure logic.
- **Verification.** Reproduce a suspected regression against the appropriate baseline when practical. Build, type checking, behavioral testing and packaging are distinct results. Use exact dependency versions and an independent witness where the code under test reports its own success. A skipped or unavailable backend is not a pass. If a mutator is used, choose plausible changed-risk faults; distinguish killed, survived, errored, equivalent and uncovered mutants. Do not compare mutation scores across tools as though they share a denominator.
- **Review evidence.** Use model judgment to explain why evidence matters, not as the only gate. An unverified concern is a hypothesis. Reuse an existing issue or PR when it covers the same defect. Prioritize by likely impact, evidence strength, and effort, not count of findings.

## Deliver

Use [the report format](references/report.md). Report at most three high-value actions in the executive summary, with additional supported observations in the detailed report if requested. Include exact commands, revisions, version information, scope, and check outcomes; separate executed results, author-reported results and static inspection. Show what changed since the last audit. A clean audit is a valid result.

Default to report-only. Do not refactor, weaken tests, change CI or dependencies, file issues, run paid services, or post review comments unless requested. Store audit artifacts in an approved location, not an automatically committed folder. When asked to set up a cadence, propose a quick local check, weekly rotating audit and targeted deeper audit after risky changes and [evaluate the mechanism](references/report.md#evaluate-the-mechanism) before adding gates. Read the [examples of useful evidence](references/examples.md) when calibrating the first run.
