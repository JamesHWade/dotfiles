# Audit report format

Use a concise Markdown report. Preserve machine-readable test output or structured results when the existing tools emit them; don't manufacture a universal score. Keep evidence local and sanitize secrets, personal information and proprietary data. Do not paste entire logs or test fixtures into external reviews.

## Run metadata

- Repository name, timestamp, audit mode, exact HEAD/base SHAs, upstream revision or lookup limitation, relevant worktree changes (or clean), scope and exclusions. Identify the revision actually tested.
- Runtime/package manager/dependency versions and lockfile state, available specialist skill names and versions if used.
- Prior audit identifier if any; note changes, old debt, and closed findings.

## Check ledger

Record one row per check (no implied passes):

| Check and exact command | Scope/revision | Outcome | Evidence / duration |
| --- | --- | --- | --- |
| Example: local type check | exact ref, locked environment | unrun | local dependency missing |

Outcomes: `pass`, `fail`, `skip`, `unrun`, `timeout`, `blocked`. A passing command may still contain warnings or skipped tests; keep those counts and distinguish explicit known limitations. Attach local evidence path or public source URL when applicable. Mark a reported third-party result as reported, not executed. Record independent baseline results separately.

## Findings

Each actionable item should include:

- Stable key (existing issue if possible), status (new, persistent, resolved, or unverified), priority, confidence, exact file:line or symbol at recorded revision.
- Expected contract and direct evidence of the problem, or a specific inspection hypothesis clearly marked as such.
- Why it matters to a caller, measurement, failure mode, future change, or maintenance cost.
- Smallest bounded next step and an observable acceptance criterion; link existing issue/PR if present rather than duplicating it.
- Verification needed, including a counterexample or regression test when applicable.

Lead with at most three decisions. Distinguish urgent correctness/security/reproducibility from maintainability advice and conventions. Report unchanged debt only if its impact warrants attention.

## Evaluate the mechanism

For the first four weeks, track actual useful findings, duplicate or false alarms, reviewer time, check cost and elapsed time, and whether the proposed tests catch seeded plausible errors in disposable/synthetic fixtures. Compare to a harmless refactor and an earlier baseline. Keep checks that help people make a decision, demote noisy checks, and never use AI judgments or arbitrary complexity/coverage thresholds as a hard gate without evidence and explicit adoption.
